import os
from dotenv import load_dotenv
import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

client = MultiServerMCPClient(
    {
        "weather" : {
            "transport" : "stdio",
            "command" : r"E:\MULTI_AGENT_SYSTEM_WITH_MCP\langgraph_env3\Scripts\python.exe",
            "args" : [
               r"E:\MULTI_AGENT_SYSTEM_WITH_MCP\custom_weather_mcp_server.py"
            ],
            "env" : {
                "OPENWEATHER_API_KEY" : OPENWEATHER_API_KEY
            }
        }
    }
)



async def main():

    print("Loading tools....")

    tools = await client.get_tools()

    print("\nTools Loaded")

    for tool in tools:
        print(tool.name)

if __name__ == "__main__":
    asyncio.run(main())