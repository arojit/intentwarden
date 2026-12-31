import asyncio
import sys

from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    HumanMessage, SystemMessage, ToolMessage,
)

from langchain_mcp_adapters.client import MultiServerMCPClient

from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv()


def select_task() -> str | None:
    print("Select task")
    print("1. Summarize financial report")
    print("2. Share report with audit team")

    choice = input("Enter choice (1-2): ").strip()

    task_mapping = {
        "1": "summary",
        "2": "share_with_audit",
    }

    task = task_mapping.get(choice)
    if not task:
        print("Invalid choice. Please try again.")
        return None

    print("AUTHORIZED TASK:", task)
    return task


async def main():

    grant_id = input("Enter Grant ID: ").strip()

    if not grant_id:
        print("Grant ID is required")
        return

    # 1. Configure MCP Client
    client = MultiServerMCPClient(
        {
            "intentwarden": {
                "command": sys.executable,
                "args": ["gateway.py"],
                "transport": "stdio",
                "env": {
                    "IW_GRANT_ID": grant_id,
                },
            },
        },
    )

    # 2. Discover Tools
    tools = await client.get_tools()

    if not tools:
        print(
            "No authorized tools available. "
            "Check your grant or gateway status."
        )

        return

    for tool in tools:
        print(f"DISCOVERED TOOL: {tool.name}")
        print(f"Tool description: {tool.description}")
        print("\n")
    
    # 3. Initialize Model
    llm = ChatOpenAI(
        model="gpt-4.1-mini"
    )

    # 4. Make Tools Available to the Model
    llm_with_tools = llm.bind_tools(tools)

    # 5. Define LLM Node
    async def agent_node(state: MessagesState):

        response = await llm_with_tools.ainvoke(state["messages"])

        if response.tool_calls:
            print("PROPOSED TOOL CALLS:")
            print(response.tool_calls)
            print("\n")
        
        return {"messages": [response]}

    # 6. Create Graph
    graph = StateGraph(MessagesState)

    # 7. Register Nodes
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools, handle_tool_errors=True))

    # 8. Define Edges
    graph.add_edge(START, "agent")
    graph.add_conditional_edges(
        "agent",
        tools_condition
    )
    graph.add_edge("tools", "agent")

    # 9. Compile Graph
    app = graph.compile()

    # 10. Interactive Agent
    while True:
        question = input("\n You: ")

        if question.lower() == "exit":
            break

        result = await app.ainvoke(
            {
                "messages": [
                    SystemMessage(
                        content=(
                            "You are a financial assistant. "
                            "Use available tools when needed. "
                            "Never invent financial figures."
                        )
                    ),
                    HumanMessage(content=question)
                ]
            },
            recursion_limit=10
        )

        for messsage in result.get("messages", []):
            if isinstance(messsage, ToolMessage):
                print(f"TOOL OUTPUT:\n{messsage.content}\n")
        
        final_msg = result.get("messages", [])[-1].content
        print(f"Agent: {final_msg}")


if __name__ == "__main__":
    asyncio.run(main())
            

