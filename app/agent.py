import json

from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent

from app import config
from app.database import SessionLocal, TaskLog
from app.tools import ALL_TOOLS

_agent = None


def get_agent():
    global _agent
    if _agent is None:
        llm = ChatGroq(api_key=config.GROQ_API_KEY, model=config.GROQ_MODEL, temperature=0)
        _agent = create_react_agent(llm, ALL_TOOLS)
    return _agent


def run_task(user_query: str):
    """Runs the agent loop: LLM decides which tool to call (if any), the tool
    executes, the result goes back to the LLM, repeat until it gives a final
    answer. Every step is logged to Postgres for traceability."""
    agent = get_agent()
    result = agent.invoke(
        {"messages": [("user", user_query)]},
        {"recursion_limit": config.MAX_ITERATIONS},
    )
    messages = result["messages"]

    steps = []
    final_answer = ""
    for msg in messages:
        msg_type = msg.__class__.__name__
        if msg_type == "AIMessage":
            if getattr(msg, "tool_calls", None):
                for tc in msg.tool_calls:
                    steps.append({"tool_call": tc["name"], "args": tc["args"]})
            elif msg.content:
                final_answer = msg.content
        elif msg_type == "ToolMessage":
            steps.append({"tool_result": msg.content})

    db = SessionLocal()
    try:
        db.add(TaskLog(user_query=user_query, steps=json.dumps(steps), final_answer=final_answer))
        db.commit()
    finally:
        db.close()

    return final_answer, steps
