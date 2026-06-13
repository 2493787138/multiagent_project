from __future__ import annotations

import argparse
import json
import sys

from .config import build_llms, setup_matplotlib_chinese_font
from .graph.build import build_graph
from .state import init_state


def main(argv: list[str] | None = None) -> int:
    setup_matplotlib_chinese_font()

    parser = argparse.ArgumentParser(prog="multiagent-app")
    parser.add_argument("query", help="用户问题")
    parser.add_argument("--debug", action="store_true", help="打印最终 state")
    args = parser.parse_args(argv)

    llm, planner_llm = build_llms()
    graph = build_graph(llm=llm, planner_llm=planner_llm)

    state0 = init_state(args.query)
    final_state = graph.invoke(state0)

    print(final_state.get("final_answer", ""))

    if args.debug:
        print("\n--- FINAL STATE (debug) ---")
        print(json.dumps(final_state, ensure_ascii=False, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
