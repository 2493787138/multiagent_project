# multiagent-app

把 `复杂多agent.ipynb` 拆成可运行的 Python 项目（LangGraph + LangChain + DashScope/Qwen 兼容模式）。

## 目录结构

- `src/multiagent_app/config.py`：模型/环境配置
- `src/multiagent_app/state.py`：GraphState 定义与初始化
- `src/multiagent_app/prompts.py`：所有 Prompt
- `src/multiagent_app/utils/json_utils.py`：安全 JSON 解析
- `src/multiagent_app/data/files.py`：数据文件发现（data/ 目录）
- `src/multiagent_app/execution/plan_exec.py`：执行查询计划 + 画图
- `src/multiagent_app/agents/*`：各 agent 节点实现
- `src/multiagent_app/graph/build.py`：组装并 compile langgraph
- `src/multiagent_app/cli.py`：命令行入口

## 快速开始

1) 安装依赖（任选其一）
```bash
pip install -e .
# 或 pip install -r requirements.txt（如你更习惯 requirements）
```

2) 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 填入 API_KEY
```

3) 准备数据
把 Excel 文件放到项目根目录的 `data/` 目录下（与你 notebook 的一致）。

4) 运行
```bash
multiagent-app "我要查询2024年的数据，给我文件路径"
multiagent-app "2024年1月，我们公司卖出了多少件产品？"
multiagent-app "把2024年每个月的销量画成折线图"
```

输出会打印最终回答；如果生成图表，会在 `outputs/charts/` 下生成 png。

## 说明

- Planner/Data/Query/Summary 的逻辑基本复刻自 notebook，同时补齐了 `graph_agent`：
  - `query_agent` 只负责生成 plan 并产出 `chart_table`
  - `graph_agent` 根据 plan 里的 chart 规范（type/x/y/title）把 `chart_table` 画成图
