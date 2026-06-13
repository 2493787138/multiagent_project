from __future__ import annotations

from langgraph.graph import StateGraph, START, END

from ..state import GraphState
from ..agents.planner import planner_node
from ..agents.data_agent import data_agent_node
from ..agents.query_agent import query_agent_node
from ..agents.graph_agent import graph_agent_node
from ..agents.summary_agent import summary_agent_node


def planner_router(state: GraphState) -> str:
    return state.get("current_node", "summary_agent")


def build_graph(llm, planner_llm):
    builder = StateGraph(GraphState)

    # 用 lambda 注入 llm
    builder.add_node("planner", lambda s: planner_node(s, planner_llm))
    builder.add_node("data_agent", lambda s: data_agent_node(s, llm))
    builder.add_node("query_agent", lambda s: query_agent_node(s, llm))
    builder.add_node("graph_agent", graph_agent_node)
    builder.add_node("summary_agent", lambda s: summary_agent_node(s, llm))

    builder.add_edge(START, "planner")
    builder.add_edge("data_agent", "planner")
    builder.add_edge("query_agent", "planner")
    builder.add_edge("graph_agent", "planner")
    builder.add_edge("summary_agent", END)

    builder.add_conditional_edges(
        "planner",
        planner_router,
        {
            "data_agent": "data_agent",
            "query_agent": "query_agent",
            "graph_agent": "graph_agent",
            "summary_agent": "summary_agent",
            "end": END,
        }
    )
    return builder.compile()
