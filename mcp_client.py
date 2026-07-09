import os
import sys
import asyncio

from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

#load_dotenv()
load_dotenv(override=True)
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATION_STACK_API_KEY = os.getenv("AVIATIONSTACK_API_KEY")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))


def _server_python(*path_parts):
    """Interpreter used to launch a stdio MCP server.

    Prefer the bundled per-server virtualenv interpreter when it exists (local
    Windows dev). On a deploy host (e.g. Render/Linux) those Windows venv paths
    don't exist, so fall back to the current interpreter — there the app, the
    Aviationstack MCP package, and the weather server all share one environment.
    """
    candidate = os.path.join(PROJECT_ROOT, *path_parts)
    return candidate if os.path.exists(candidate) else sys.executable


AVIATION_SERVER_PYTHON = _server_python(
    "aviationstack-mcp", ".venv", "Scripts", "python.exe"
)
WEATHER_SERVER_PYTHON = _server_python(
    "langgraph_env3", "Scripts", "python.exe"
)
WEATHER_SERVER_SCRIPT = os.path.join(PROJECT_ROOT, "custom_weather_mcp_server.py")

client = MultiServerMCPClient(
    {
        "tavily": {
            "transport": "streamable_http",
            "url": f"https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}"
        },

        "aviationstack": {
            "transport": "stdio",
            "command": AVIATION_SERVER_PYTHON,
            "args": [
                "-m",
                "aviationstack_mcp",
                "mcp",
                "run"
            ],
            "env": {
                "AVIATION_STACK_API_KEY": AVIATION_STACK_API_KEY
            }
        },

        "weather": {
            "transport": "stdio",
            "command": WEATHER_SERVER_PYTHON,
            "args": [
                WEATHER_SERVER_SCRIPT
            ],
            "env": {
                "OPENWEATHER_API_KEY": OPENWEATHER_API_KEY
            }
        }



    }

)


# tools discovery
# async def main():

#     tools = await client.get_tools()

#     print("\nAvailable MCP Tools:\n")

#     for tool in tools:
#         print(tool.name)


# async def main():
#     tools = await client.get_tools()

#     search_tool = next(
#         tool
#         for tool in tools
#         if tool.name == "tavily_search"
#     )

#     result = await search_tool.ainvoke(
#         {
#             "query": "Best hotels in Delhi"
#         }
#     )

#     print(result)

# asyncio.run(main()) 


# search_tool = None

# async def initialize_mcp():
#     global search_tool
#     if search_tool is not None:
#         return

#     tools = await client.get_tools()
#     print("\nAvailable MCP Tools:")

#     for tool in tools:
#         print(tool.name)

#     search_tool = next(
#         tool
#         for tool in tools
#         if tool.name == "tavily_search"
#     )



search_tool = None
aviation_tools = {}

async def initialize_mcp():

    global search_tool
    global aviation_tools

    if search_tool is not None and aviation_tools:
        return

    tavily_tools = await client.get_tools(server_name="tavily")
    aviationstack_tools = await client.get_tools(server_name="aviationstack")

    search_tool = next(
        tool
        for tool in tavily_tools
        if tool.name == "tavily_search"
    )

    aviation_tools = {
        tool.name: tool
        for tool in aviationstack_tools
    }





async def tavily_mcp_search(query: str):
    await initialize_mcp()
    result = await search_tool.ainvoke(
        {
            "query": query
        }
    )
    return result




async def aviation_mcp_call(
    tool_name: str,
    tool_args: dict = None
):

    tools = await client.get_tools(server_name="aviationstack")

    tool = next(
        t for t in tools
        if t.name == tool_name
    )

    result = await tool.ainvoke(
        tool_args or {}
    )

    return result



async def get_airports():

    await initialize_mcp()

    tool = aviation_tools.get("list_airports")

    if not tool:
        return "Airport tool unavailable"

    result = await tool.ainvoke({})

    return result


async def get_airport():
    return await get_airports()


async def get_airlines():

    await initialize_mcp()

    tool = aviation_tools.get("list_airlines")

    if not tool:
        return "Airline tool unavailable"

    result = await tool.ainvoke({})

    return result





weather_tool = None
forecast_tool = None


async def initialize_weather_tools():

    global weather_tool, forecast_tool

    if weather_tool is not None:
        return

    tools = await client.get_tools(server_name="weather")

    weather_tool = next(
        t for t in tools
        if t.name == "current_weather"
    )

    forecast_tool = next(
        t for t in tools
        if t.name == "get_forecast"
    )


async def weather_mcp_search(city: str):

    await initialize_weather_tools()

    return await weather_tool.ainvoke(
        {
            "city": city
        }
    )


async def forecast_mcp_search(city: str):

    await initialize_weather_tools()

    return await forecast_tool.ainvoke(
        {
            "city": city
        }
    )




from langchain_groq import ChatGroq

# LLM
llm = ChatGroq(
    model="llama-3.3-70b-versatile"
)

###################################
# Destination Extractor
###################################

def extract_destination(query: str):

    prompt = f"""
    Extract only the destination city or country.

    Query:
    {query}

    Return only destination name.
    """

    response = llm.invoke(prompt)

    return response.content.strip()


def extract_travel_route(query: str):
    """Extract the origin and destination cities from a travel query."""

    prompt = f"""
    Extract the origin (departure) city and destination (arrival) city from this travel query.

    Query:
    {query}

    Respond in exactly this format, with no extra text:
    origin: <city name, or NONE if not mentioned>
    destination: <city name>
    """

    response = llm.invoke(prompt)

    origin = ""
    destination = ""

    for line in response.content.strip().splitlines():
        line = line.strip()
        if line.lower().startswith("origin:"):
            value = line.split(":", 1)[1].strip()
            origin = "" if value.upper() == "NONE" else value
        elif line.lower().startswith("destination:"):
            destination = line.split(":", 1)[1].strip()

    return origin, destination


if __name__ == "__main__":
    asyncio.run()