from __future__ import annotations
from langchain_core.messages import SystemMessage, HumanMessage

from ..prompts import SUMMARY_AGENT_PROMPT
from ..state import GraphState


def summary_agent_node(state: GraphState, llm) -> GraphState:
    user_query = state["user_query"]
    messages = [
        SystemMessage(content=SUMMARY_AGENT_PROMPT.format(
            error=state.get("error",""),
            results=state.get("results",{}),
            artifacts=state.get("artifacts",{}),
            data_sources=state.get("data_sources",[]),
        )),
        HumanMessage(content=f"用户的问题是：{user_query}"),
    ]
    resp = llm.invoke(messages)
    state["final_answer"] = resp.content
    state["is_finished"] = True
    state["current_node"] = "end"
    return state
