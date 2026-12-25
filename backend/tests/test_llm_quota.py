"""test_llm_quota.py —— 额度计费纯逻辑：T1.10 Ollama 本地模型只记录不扣减。"""
import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.api.v1.llm_quota import _compute_charge


def test_ollama_charge_is_zero_even_without_price(monkeypatch):
    """本地 Ollama：不查价格、不计费——即使价格表里没有该模型也不报错。"""
    from app.api.v1 import llm_quota as lq

    monkeypatch.setattr(lq, "get_model_price", lambda model: None)
    points, is_ollama = _compute_charge("ollama", "qwen3:32b", 7000, 1800)
    assert is_ollama is True
    assert points == Decimal("0")


def test_ollama_provider_case_insensitive(monkeypatch):
    from app.api.v1 import llm_quota as lq

    monkeypatch.setattr(lq, "get_model_price", lambda model: None)
    _, is_ollama = _compute_charge("Ollama", "qwen3:32b", 1, 1)
    assert is_ollama is True


def test_online_model_charges_points(monkeypatch):
    """线上模型按百万 token 价格计分：2 元入 / 8 元出。"""
    from app.api.v1 import llm_quota as lq

    monkeypatch.setattr(lq, "get_model_price", lambda model: (2, 8))
    points, is_ollama = _compute_charge("deepseek", "deepseek-chat", 1_000_000, 1_000_000)
    assert is_ollama is False
    assert points == (Decimal(2) + Decimal(8)) * lq.POINTS_PER_YUAN
