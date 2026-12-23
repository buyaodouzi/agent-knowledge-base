"""app/core/model_catalog.py —— 厂商模型目录：厂商 → 模型 + 价格 + OpenAI 兼容接口地址。

价格（input_price / output_price）单位为「元 / 百万 token」，为预设值，可按官方价调整。
积分率 = 价格 × POINTS_PER_YUAN（1 元 = 100 积分）。
"""
from __future__ import annotations

from decimal import Decimal

# 充值兑率：1 元 = 100 积分
POINTS_PER_YUAN = 100

MODEL_CATALOG: list[dict] = [
    {
        "provider": "DeepSeek",
        "api_base": "https://api.deepseek.com/v1",
        "models": [
            {"name": "deepseek-chat", "input_price": 0.27, "output_price": 1.10},
            {"name": "deepseek-reasoner", "input_price": 0.55, "output_price": 2.19},
            {"name": "deepseek-v4-pro", "input_price": 0.50, "output_price": 2.00},
            {"name": "deepseek-v4-flash", "input_price": 0.10, "output_price": 0.40},
        ],
    },
    {
        "provider": "Kimi",
        "api_base": "https://api.moonshot.cn/v1",
        "models": [
            {"name": "kimi-k3", "input_price": 3.00, "output_price": 15.00},
            {"name": "moonshot-v1-8k", "input_price": 12.00, "output_price": 12.00},
            {"name": "moonshot-v1-32k", "input_price": 24.00, "output_price": 24.00},
        ],
    },
    {
        "provider": "Qwen",
        "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "models": [
            {"name": "qwen-plus", "input_price": 0.80, "output_price": 2.00},
            {"name": "qwen-turbo", "input_price": 0.30, "output_price": 0.60},
            {"name": "qwen-max", "input_price": 2.40, "output_price": 9.60},
            {"name": "qwen3.8-max", "input_price": 2.00, "output_price": 8.00},
        ],
    },
    {
        "provider": "GLM",
        "api_base": "https://open.bigmodel.cn/api/paas/v4",
        "models": [
            {"name": "glm-5", "input_price": 1.00, "output_price": 4.00},
            {"name": "glm-4.6", "input_price": 0.50, "output_price": 2.00},
            {"name": "glm-4-flash", "input_price": 0.10, "output_price": 0.30},
        ],
    },
    {
        "provider": "Ollama",
        "api_base": "http://host.docker.internal:11434/v1",
        # 本地模型没有固定清单：前端据此提供「手动输入模型名」入口（如 qwen3:32b / bge-m3）
        "models": [],
    },
]


def model_names() -> dict[str, list[str]]:
    """厂商 → 模型名列表（前端下拉用）。"""
    return {e["provider"]: [m["name"] for m in e["models"]] for e in MODEL_CATALOG}


def api_bases() -> dict[str, str]:
    """厂商 → api_base。"""
    return {e["provider"]: e["api_base"] for e in MODEL_CATALOG}


def get_model_price(model_name: str) -> tuple[Decimal, Decimal] | None:
    """按模型名返回 (输入价, 输出价)，单位「元/百万token」；找不到返回 None。"""
    for e in MODEL_CATALOG:
        for m in e["models"]:
            if m["name"] == model_name:
                return Decimal(str(m["input_price"])), Decimal(str(m["output_price"]))
    return None
