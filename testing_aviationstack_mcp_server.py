import os
from dotenv import load_dotenv
import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

AVIATION_STACK_API_KEY = os.getenv("AVIATIONSTACK_API_KEY")

client = MultiServerMCPClient(
    {
        "aviationstack" : {
            "transport" : "stdio",
            "command" : r"E:\MULTI_AGENT_SYSTEM_WITH_MCP\aviationstack-mcp\.venv\Scripts\python.exe",
            "args" : [
                "-m",
                "aviationstack_mcp",
                "mcp",
                "run"
            ],
            "env" : {
                "AVIATION_STACK_API_KEY" : AVIATION_STACK_API_KEY
            }
        }
    }
)



async def main():
    tools = await client.get_tools()

    print("\nAvailable tools")

    for tool in tools:
        print(tool.name)

asyncio.run(main())