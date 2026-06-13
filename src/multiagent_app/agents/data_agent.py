from __future__ import annotations
from langchain_core.messages import SystemMessage, HumanMessage

from ..data.files import get_available_data
from ..prompts import DATA_SYSTEM_PROMPT
from ..state import GraphState
from ..utils.json_utils import safe_json_loads


def data_agent_node(state: GraphState, llm, data_dir: str = "data") -> GraphState:
    available_data = get_available_data(data_dir)
    user_query = state["user_query"]

    messages = [
        SystemMessage(content=DATA_SYSTEM_PROMPT.format(available_data=available_data)),
        HumanMessage(content=f"用户的问题是：{user_query}"),
    ]
    resp = llm.bind(temperature=0).invoke(messages)
    parsed = safe_json_loads(resp.content)

    state["data_sources"] = parsed.get("data_sources", []) or []
    state["error"] = parsed.get("error", "") or ""
    state["current_node"] = "planner"
    state["agent_count"] = state["agent_count"] + 1
    return state
