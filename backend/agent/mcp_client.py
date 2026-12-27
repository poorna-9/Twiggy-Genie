
import os
from dotenv import load_dotenv
from fastmcp.client import Client
from langchain.mcp import MCPAdapter

load_dotenv()


async def get_mcp_tools(user_token: str):
    mcp_url = os.getenv(
        "MCP_SERVER_URL",
        "http://localhost:8001/mcp"
    )

    client = Client(mcp_url, auth=user_token)

    async with MCPAdapter(client) as adapter:
        tools = await adapter.list_tools()

    return tools
