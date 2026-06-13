from __future__ import annotations

from pathlib import Path
import pandas as pd
from langchain_core.messages import SystemMessage, HumanMessage

from ..execution.plan_exec import execute_plan_no_chart
from ..prompts import QUERY_SYSTEM_PROMPT
from ..state import GraphState
from ..utils.json_utils import safe_json_loads


def query_agent_node(state: GraphState, llm) -> GraphState:
    user_query = state["user_query"]

    if not state.get("data_sources"):
        state["error"] = "data_sources 为空，无法查询。"
        state["is_finished"] = True
        state["current_node"] = "summary_agent"
        return state

    messages = [
        SystemMessage(content=QUERY_SYSTEM_PROMPT),
        HumanMessage(content=f"用户问题：{user_query}\n请输出查询计划 JSON："),
    ]
    resp = llm.bind(temperature=0).invoke(messages)
    plan = safe_json_loads(resp.content)

    dfs = []
    for path in state["data_sources"]:
        p = Path(path)
        if not p.exists():
            state.setdefault("results", {}).setdefault("warnings", []).append(f"数据文件不存在：{path}")
            continue
        dfs.append(pd.read_excel(p))

    if not dfs:
        state["error"] = "选择的数据文件均无法读取（不存在或为空）。"
        state["is_finished"] = True
        state["current_node"] = "summary_agent"
        return state

    df = pd.concat(dfs, ignore_index=True)

    try:
        exec_result = execute_plan_no_chart(df, plan)
    except Exception as e:
        state["error"] = f"execute_plan 执行失败：{type(e).__name__}: {e}"
        state.setdefault("results", {})["plan"] = plan
        state["is_finished"] = True
        state["current_node"] = "summary_agent"
        return state

    state.setdefault("results", {})["plan"] = plan
    state["results"]["query_result"] = exec_result
    state["results"]["chart_table"] = exec_result.get("chart_table", [])
    state["current_node"] = "planner"
    state["agent_count"] = state["agent_count"] + 1
    return state
