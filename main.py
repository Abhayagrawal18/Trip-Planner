import os
from typing import TypedDict , Annotated
import operator
import asyncio
import json

import psycopg
from psycopg.rows import dict_row
from langgraph.graph import StateGraph , START , END
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import AnyMessage , HumanMessage , AIMessage , SystemMessage

from langchain_groq import ChatGroq

# from mcp_client import tavily_mcp_search
# from tools.tavily_tool import tavily_search
# from tools.flight_tool import search_flights

from mcp_client import get_airlines


from mcp_client import (
    tavily_mcp_search,
    get_airlines,
    get_airport,
    aviation_mcp_call , extract_destination , extract_travel_route , forecast_mcp_search , weather_mcp_search

)

from dotenv import load_dotenv

load_dotenv()

llm = ChatGroq(
    model = "llama-3.3-70b-versatile"
)

DATABASE_URL = os.getenv("DATABASE_URL")

# Defining the state
class TravelState(TypedDict):
    messages : Annotated[list[AnyMessage] , operator.add]
    user_query : str
    flight_results : str
    hotel_results : str
    itinerary : str
    final_response : str
    llm_calls : int # just to check how many times the llm calls
    weather_results : str
    weather_data : dict # structured weather (current + forecast) for frontend cards

# def flight_agent(state : TravelState):
#     query = state["user_query"]
#     flight_data = search_flights(query)

#     return {
#         "flight_results" : flight_data,
#         "messages" : [
#             AIMessage(content = f"Flights result fetched")

#         ],
#         "llm_calls" : state.get("llm_calls" , 0) + 1
#     }

# Flight tool route Prompt
FLIGHT_AGENT_PROMPT = """
You are a travel flight expert

User Query:
{user_query}

Airport Information:
{airport_data}

Airline Information:
{airline_data}

Generate:

1.Likely departure airport
2.Likely arrival airport
3.Airlines serving this route
4.Typical flight duration
5.Estimated airfare range
6.Peak season pricing warning
7.Booking advice

Return concise travel guidance.
"""

def _extract_text(payload):
    if payload is None:
        return ""
    if isinstance(payload, str):
        return payload.strip()
    if isinstance(payload, dict):
        if isinstance(payload.get("text"), str):
            return payload["text"].strip()
        if isinstance(payload.get("content"), str):
            return payload["content"].strip()
        return json.dumps(payload, ensure_ascii=False)
    if isinstance(payload, list):
        parts = []
        for item in payload:
            text = _extract_text(item)
            if text:
                parts.append(text)
        return "\n".join(parts)
    return str(payload)


def _parse_json(payload):
    raw = _extract_text(payload)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def _format_catalog_data(payload):
    parsed = _parse_json(payload)
    if isinstance(parsed, list):
        lines = []
        for item in parsed[:5]:
            if isinstance(item, dict):
                name = item.get("airport_name") or item.get("airline_name") or item.get("name") or "Unknown"
                code = item.get("iata_code") or item.get("icao_code") or ""
                country = item.get("country_name") or ""
                extra = f" ({code})" if code else ""
                suffix = f" - {country}" if country else ""
                lines.append(f"- {name}{extra}{suffix}")
        if lines:
            return "\n".join(lines)

    raw = _extract_text(payload)
    return raw[:4000] if raw else "No catalog data returned."


def _format_hotel_data(payload):
    parsed = _parse_json(payload)
    if isinstance(parsed, dict):
        results = parsed.get("results", [])
        if isinstance(results, list) and results:
            formatted = []
            for idx, item in enumerate(results[:5], 1):
                if isinstance(item, dict):
                    title = item.get("title") or "Hotel"
                    content = item.get("content") or ""
                    url = item.get("url") or ""
                    snippet = content.replace("\n", " ").strip()
                    formatted.append(f"{idx}. {title}\n   - {snippet[:220]}\n   - Source: {url}")
            if formatted:
                return "\n\n".join(formatted)

    raw = _extract_text(payload)
    return raw[:4000] if raw else "No hotel data returned."


def _format_weather_data(current_payload, forecast_payload):
    """Parse the raw MCP weather/forecast responses into a clean structured dict.

    The weather MCP server already returns structured JSON; langchain-mcp-adapters
    wraps it as [{"type": "text", "text": "<json>", ...}], so we unwrap + parse here.
    """
    current_parsed = _parse_json(current_payload)
    forecast_parsed = _parse_json(forecast_payload)

    current = {}
    if isinstance(current_parsed, dict) and "temperature_c" in current_parsed:
        current = {
            "city": current_parsed.get("city"),
            "temperature_c": current_parsed.get("temperature_c"),
            "feels_like_c": current_parsed.get("feels_like_c"),
            "humidity": current_parsed.get("humidity"),
            "condition": current_parsed.get("condition"),
            "wind_speed": current_parsed.get("wind_speed"),
        }

    forecast = []
    if isinstance(forecast_parsed, dict):
        for item in (forecast_parsed.get("forecast") or [])[:5]:
            if isinstance(item, dict):
                forecast.append(
                    {
                        "datetime": item.get("datetime"),
                        "temperature": item.get("temperature"),
                        "weather": item.get("weather"),
                    }
                )

    return {"current": current, "forecast": forecast}


def _weather_text_summary(structured):
    """Render structured weather as a compact human-readable string for LLM prompts."""
    if not isinstance(structured, dict):
        return "No weather data returned."

    current = structured.get("current") or {}
    forecast = structured.get("forecast") or []

    lines = []
    if current:
        lines.append(
            "Current weather in {city}: {temp}°C (feels like {feels}°C), "
            "{cond}, humidity {hum}%, wind {wind} m/s.".format(
                city=current.get("city", "the destination"),
                temp=current.get("temperature_c"),
                feels=current.get("feels_like_c"),
                cond=current.get("condition"),
                hum=current.get("humidity"),
                wind=current.get("wind_speed"),
            )
        )

    if forecast:
        lines.append("Forecast:")
        for item in forecast:
            lines.append(
                f"- {item.get('datetime')}: {item.get('temperature')}°C, {item.get('weather')}"
            )

    return "\n".join(lines) if lines else "No weather data returned."


async def _flight_agent(state : TravelState):
    print("\nINSIDE FLIGHT AGENT")

    query = state["user_query"]

    try:
        origin_city, destination_city = extract_travel_route(query)

        arrival_airports = await aviation_mcp_call(
            "list_airports",
            {"limit": 5, "offset": 0, "search": destination_city}
        )

        airport_data = f"Airports near {destination_city}:\n{_format_catalog_data(arrival_airports)}"

        if origin_city:
            departure_airports = await aviation_mcp_call(
                "list_airports",
                {"limit": 5, "offset": 0, "search": origin_city}
            )
            airport_data += f"\n\nAirports near {origin_city}:\n{_format_catalog_data(departure_airports)}"

        airlines = await aviation_mcp_call(
            "list_airlines",
            {"limit": 5, "offset": 0, "search": ""}
        )

        prompt = FLIGHT_AGENT_PROMPT.format(
            user_query = query,
            airport_data = airport_data,
            airline_data = _format_catalog_data(airlines)
        )

        response = llm.invoke([
            SystemMessage(
                content = "You are an expert travel flight planner"
            ),
            HumanMessage(content = prompt)
        ])

        flight_data = response.content

    except Exception as e:
        flight_data = f"flight information unavailable: {str(e)}"

    return {
        "flight_results" : flight_data,
        "messages" : [
            AIMessage(
                content="Flight recommendation generated"
            )
        ],
        "llm_calls" : state.get("llm_calls" , 0) + 1

    }

async def _hotel_agent(state : TravelState):
    try:
        query = f"Best hotels for {state['user_query']}"
        hotel_results = _format_hotel_data(await tavily_mcp_search(query))
    except Exception as e:
        hotel_results = f"hotel information unavailable: {str(e)}"

    return {
        "hotel_results" : hotel_results,
        "messages" : [
            AIMessage(content = "Hotel information fetched")
        ],
        "llm_calls" : state.get("llm_calls" , 0) + 1
    }


async def _weather_agent(state : TravelState):
    city = extract_destination(state["user_query"])

    try:
        current_payload = await weather_mcp_search(city)
        forecast_payload = await forecast_mcp_search(city)

        weather_data = _format_weather_data(current_payload, forecast_payload)
        weather_results = _weather_text_summary(weather_data)
    except Exception as e:
        weather_data = {"current": {}, "forecast": []}
        weather_results = f"weather information unavailable: {str(e)}"

    return {
        "weather_results" : weather_results,
        "weather_data" : weather_data,
        "messages" : [
            AIMessage(
                content = "Weather information fetched"
            )
        ]

    }

async def _itinerary_agent(state : TravelState):
    prompt = f"""
    Create a travel itinerary.

    User Query
    {state['user_query']}

    Flight Results
    {state['flight_results']}
     
    Hotel Results
    {state['hotel_results']}
    
    Weather  Information
    {state['weather_results']}

    """
 
    response = llm.invoke([
        SystemMessage(
            content = "You are an expert travel planner"
        ),
        HumanMessage(content = prompt)
    ])

    return {
        "itinerary" : response.content,
        "messages" : [response],
        "llm_calls" : state.get("llm_calls" , 0) + 1 
    }


async def _final_agent(state : TravelState):
    prompt = f"""
    Create a polished final travel plan.

    User Query:
    {state['user_query']}

    Flight Results:
    {state['flight_results']}

    Hotel Results:
    {state['hotel_results']}

    Itinerary:
    {state['itinerary']}
    """

    response = llm.invoke([
        SystemMessage(content="You are a senior travel planner"),
        HumanMessage(content=prompt)
    ])

    return {
        "final_response" : response.content,
        "messages" : [response],
        "llm_calls" : state.get("llm_calls" , 0) + 1
    }


graph = StateGraph(TravelState)

def flight_agent(state: TravelState):
    return asyncio.run(_flight_agent(state))

def hotel_agent(state: TravelState):
    return asyncio.run(_hotel_agent(state))

def weather_agent(state: TravelState):
    return asyncio.run(_weather_agent(state))

def itinerary_agent(state: TravelState):
    return asyncio.run(_itinerary_agent(state))

def final_agent(state: TravelState):
    return asyncio.run(_final_agent(state))


graph.add_node("flight_agent" , flight_agent)
graph.add_node("hotel_agent" , hotel_agent)
graph.add_node("weather_agent" , weather_agent)
graph.add_node("itinerary_agent" , itinerary_agent)
graph.add_node("final_agent" , final_agent)


graph.add_edge(START, "flight_agent")
graph.add_edge("flight_agent", "hotel_agent")
graph.add_edge("hotel_agent", "weather_agent")
graph.add_edge("weather_agent" , "itinerary_agent")
graph.add_edge("itinerary_agent", "final_agent")
graph.add_edge("final_agent", END)

print("DATABASE_URL:", DATABASE_URL)


_conn = psycopg.connect(
    DATABASE_URL,
    autocommit=True,
    row_factory=dict_row,
    prepare_threshold=0,
)

checkpointer = PostgresSaver(_conn)
checkpointer.setup()

app = graph.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    config = {
        "configurable": {
            "thread_id": "user_abhay1"
        }
    }

    user_input = input("Enter travel request: ")

    result = app.invoke(
        {
            "messages": [
                HumanMessage(content=user_input)
            ],
            "user_query": user_input,
            "flight_results": "",
            "hotel_results": "",
            "itinerary": "",
            "final_response": "",
            "llm_calls": 0
        },
        config=config
    )

    print("\nFINAL RESPONSE:\n")

    for msg in result["messages"]:
        print(msg.content)
