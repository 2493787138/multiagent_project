from __future__ import annotations
from langchain_core.messages import SystemMessage, HumanMessage

from ..prompts import PLANNER_SYSTEM_PROMPT
from ..state import GraphState
from ..utils.json_utils import safe_json_loads


def planner_node(state: GraphState, planner_llm) -> GraphState:
    user_query = state["user_query"]

    messages = [
        SystemMessage(content=PLANNER_SYSTEM_PROMPT.format(state=state)),
        HumanMessage(content=f"用户的问题是：{user_query}"),
    ]
    resp = planner_llm.bind(temperature=0).invoke(messages)
    parsed = safe_json_loads(resp.content)

    state["error"] = parsed.get("error", "") or ""
    state["current_node"] = parsed.get("next_agent", "summary_agent")
    state["manager_advice"] = parsed.get("manager_advice", "")

    return state
