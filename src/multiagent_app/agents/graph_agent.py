from __future__ import annotations

from ..execution.plan_exec import render_chart_from_table
from ..state import GraphState


def graph_agent_node(state: GraphState) -> GraphState:
    plan = state.get("results", {}).get("plan", {}) or {}
    chart = plan.get("chart", None)
    chart_table = state.get("results", {}).get("chart_table", []) or []

    try:
        chart_path = render_chart_from_table(chart_table, chart)
    except Exception as e:
        state["error"] = f"graph_agent 画图失败：{type(e).__name__}: {e}"
        state["current_node"] = "summary_agent"
        state["is_finished"] = True
        return state

    if chart_path:
        state.setdefault("artifacts", {}).setdefault("charts", []).append(chart_path)

    state["current_node"] = "planner"
    state["agent_count"] = state["agent_count"] + 1
    return state
