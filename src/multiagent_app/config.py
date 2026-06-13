from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

import matplotlib.pyplot as plt


@dataclass(frozen=True)
class LLMConfig:
    base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    api_key_env: str = "API_KEY"
    model_default: str = "qwen-flash"
    model_planner: str = "qwen-turbo"


def setup_matplotlib_chinese_font() -> None:
    # notebook 里的中文字体设置：尽量保持一致；若环境没该字体也不会崩溃
    try:
        plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
        plt.rcParams["axes.unicode_minus"] = False
    except Exception:
        pass


def load_env() -> None:
    load_dotenv()


def build_llms(cfg: LLMConfig = LLMConfig(), temperature: float = 0.7) -> tuple[ChatOpenAI, ChatOpenAI]:
    """返回 (llm, planner_llm)"""
    load_env()
    api_key = os.getenv(cfg.api_key_env)
    if not api_key:
        raise RuntimeError(
            f"Missing env var {cfg.api_key_env}. Copy .env.example -> .env and fill your key."
        )

    llm = ChatOpenAI(
        model=cfg.model_default,
        api_key=api_key,
        base_url=cfg.base_url,
        temperature=temperature,
    )
    planner_llm = ChatOpenAI(
        model=cfg.model_planner,
        api_key=api_key,
        base_url=cfg.base_url,
        temperature=temperature,
    )
    return llm, planner_llm
