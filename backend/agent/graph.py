
import os

from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from agent.prompts import SYSTEM_PROMPT
from agent.mcp_client import get_mcp_tools


load_dotenv()


# Shared checkpointer.
# Conversations remain available while this process is running.
checkpointer = InMemorySaver()


def get_llm():

    model_name = os.getenv(
        "OPENAI_MODEL",
        "gpt-4o-mini",
    )

    return ChatOpenAI(
        model=model_name,
        temperature=0,
    )


async def run_agent(
    message: str,
    conversation_id: str,
    user_id: str,
    user_token: str,
):

    # Load tools exposed by our MCP server.
    tools = await get_mcp_tools(user_token)

    # Create the LangGraph agent.
    agent = create_agent(
        model=get_llm(),
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )

    # Scope each conversation to its authenticated user.
    thread_id = f"{user_id}:{conversation_id}"

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    # Invoke the agent.
    response = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": message,
                }
            ]
        },
        config=config,
    )

    # Extract the latest assistant response.
    messages = response["messages"]

    for msg in reversed(messages):
        if msg.type == "ai" and msg.content:
            if isinstance(msg.content, str):
                return msg.content

            return str(msg.content)

    return "Sorry, I couldn't generate a response."
