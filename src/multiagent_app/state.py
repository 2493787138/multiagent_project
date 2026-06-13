from __future__ import annotations
from typing import Any, TypedDict


class GraphState(TypedDict):
    user_query: str
    task_type: str

    manager_advice: str
    error: str

    data_sources: list[str]          # 由 data_agent 决定
    final_answer: str
    current_node: str

    results: dict[str, Any]
    artifacts: dict[str, Any]
    is_finished: bool
    agent_count: int


def init_state(user_query: str) -> GraphState:
    return {
        "user_query": user_query,
        "task_type": "",
        "error": "",
        "data_sources": [],
        "manager_advice": "",
        "current_node": "planner",
        "results": {},
        "final_answer": "",
        "artifacts": {"charts": []},
        "agent_count": 0,
        "is_finished": False,
    }
