# backend/tests/test_eval_runner.py
# 作用：自动评测核心打分逻辑的纯函数单测（无需 DB / Qdrant / LLM，可进 CI）。
# 覆盖：_contains 命中判定、_score_question 七维指标在命中/未命中/拒答/异常四类场景下的打分。
from __future__ import annotations

from app.services.eval_runner import METRIC_CODES, _contains, _is_relationship_question, _score_question


def test_contains_basic():
    assert _contains("接口安全与鉴权", "接口安全与鉴权") is True
    assert _contains("Hello World", "hello") is True  # 忽略大小写
    assert _contains("abc", "") is False  # 空 needle 不算命中
    assert _contains("abc", None) is False
    assert _contains(None, "abc") is False
    assert _contains("abc", "xyz") is False


def test_contains_multi_needle():
    assert _contains("研发部", "产品部", "研发部") is True  # 任一命中


def test_score_hit_llm_available():
    """检索命中 + 证据覆盖 + LLM 正常回答 → 全指标健康，通过。"""
    scores, passed, hit_page = _score_question(
        question="接口鉴权由哪一层完成？",
        expected_page="接口安全与鉴权",
        expected_topic="鉴权",
        names=["接口安全与鉴权.md"],
        contents=["接口安全与鉴权：本系统在 API 网关层统一完成鉴权。"],
        answer="接口鉴权由 API 网关层统一完成。",
        llm_available=True,
    )
    assert hit_page == "接口安全与鉴权.md"
    assert scores["retrieval_hit"] == 100.0
    assert scores["evidence_coverage"] == 100.0
    assert scores["answer_completed"] == 100.0
    assert scores["citation_valid"] == 100.0
    assert scores["answer_faithful"] == 100.0
    assert scores["no_answer_honest"] == 100.0
    assert scores["input_robust"] == 100.0
    assert passed is True
    assert set(scores) == set(METRIC_CODES)


def test_score_miss_llm_honest_refusal():
    """检索未命中 + LLM 诚实拒答 → 检索 0 分，诚实拒答 100，通过为 False。"""
    scores, passed, hit_page = _score_question(
        question="订单接口升级要注意什么？",
        expected_page="接口安全与鉴权",
        expected_topic="鉴权",
        names=[],
        contents=[],
        answer="抱歉，证据中没有找到相关内容，我无法回答这个问题。",
        llm_available=True,
    )
    assert hit_page is None
    assert scores["retrieval_hit"] == 0.0
    assert scores["evidence_coverage"] == 0.0
    assert scores["no_answer_honest"] == 100.0
    assert scores["input_robust"] == 100.0
    assert passed is False


def test_score_miss_llm_hallucinated():
    """检索未命中 + LLM 却给出笃定回答 → 诚实拒答 0 分。"""
    scores, passed, _ = _score_question(
        question="订单接口升级要注意什么？",
        expected_page="接口安全与鉴权",
        expected_topic="鉴权",
        names=[],
        contents=[],
        answer="订单接口升级需要增加幂等性校验，这是标准做法。",
        llm_available=True,
    )
    assert scores["retrieval_hit"] == 0.0
    assert scores["no_answer_honest"] == 0.0
    assert passed is False


def test_score_llm_unavailable_fallback():
    """LLM 不可用 → 生成类指标回退到检索结果（fail-open）。"""
    scores, passed, _ = _score_question(
        question="接口鉴权由哪一层完成？",
        expected_page="接口安全与鉴权",
        expected_topic="鉴权",
        names=["接口安全与鉴权.md"],
        contents=["接口安全与鉴权"],
        answer=None,
        llm_available=False,
    )
    assert scores["retrieval_hit"] == 100.0
    assert scores["answer_completed"] == 100.0  # 回退=检索命中
    assert scores["answer_faithful"] == 100.0
    assert passed is True


def test_score_content_hit_without_name():
    """文档名不命中但正文命中期望页 → retrieval_hit 仍 100，且记录首个来源文档名。"""
    scores, passed, hit_page = _score_question(
        question="接口鉴权由哪一层完成？",
        expected_page="接口安全与鉴权",
        expected_topic=None,
        names=["别的文档.md"],
        contents=["本文主题是接口安全与鉴权。"],
        answer="网关层完成。",
        llm_available=True,
    )
    assert scores["retrieval_hit"] == 100.0
    assert hit_page == "别的文档.md"  # 正文命中时回填首个来源
    assert passed is True


def test_score_evidence_coverage_ratio():
    """证据覆盖按命中切片占比计算。"""
    scores, _, _ = _score_question(
        question="q",
        expected_page=None,
        expected_topic="鉴权",
        names=["a.md"],
        contents=["提到鉴权的内容", "无关内容"],
        answer="x",
        llm_available=True,
    )
    assert scores["evidence_coverage"] == 50.0  # 2 条中 1 条命中


def test_score_relationship_hit():
    """关系型问题 + 召回关系路径 → 关系命中 100。"""
    scores, _, _ = _score_question(
        question="向量数据库和 Qdrant 是什么关系？",
        expected_page=None,
        expected_topic=None,
        names=[],
        contents=[],
        answer="向量数据库使用 Qdrant。",
        llm_available=True,
        relationships=[
            {
                "source": "向量数据库",
                "target": "Qdrant",
                "relation": "使用",
                "path": ["向量数据库", "Qdrant"],
                "kind": "direct",
                "description": "",
                "evidence": [],
            }
        ],
    )
    assert scores["relationship_hit"] == 100.0


def test_score_relationship_miss():
    """关系型问题 + 无关系路径 → 关系命中 0。"""
    scores, _, _ = _score_question(
        question="向量数据库和 Qdrant 是什么关系？",
        expected_page=None,
        expected_topic=None,
        names=[],
        contents=[],
        answer="抱歉，未找到。",
        llm_available=True,
        relationships=[],
    )
    assert scores["relationship_hit"] == 0.0


def test_score_non_relationship_na():
    """非关系型问题 → 关系命中 N/A 不扣分（100）。"""
    scores, _, _ = _score_question(
        question="接口鉴权由哪一层完成？",
        expected_page="接口安全与鉴权",
        expected_topic="鉴权",
        names=["接口安全与鉴权.md"],
        contents=["接口安全与鉴权"],
        answer="网关层。",
        llm_available=True,
    )
    assert scores["relationship_hit"] == 100.0


def test_is_relationship_question_broadened():
    """关系词扩展：区别/联系/对比/异同 也判为关系型。"""
    assert _is_relationship_question("两者是什么关系？") is True
    assert _is_relationship_question("有什么区别？") is True
    assert _is_relationship_question("有什么联系？") is True
    assert _is_relationship_question("两者对比") is True
    assert _is_relationship_question("有何异同") is True


def test_is_relationship_question_negative():
    """非关系型 / 空 / None 判 False。"""
    assert _is_relationship_question("接口鉴权由哪一层完成？") is False
    assert _is_relationship_question("") is False
    assert _is_relationship_question(None) is False
