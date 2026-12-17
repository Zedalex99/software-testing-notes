"""
真实检索集成用例：不打桩，直接用 ChromaDB + 默认 embedding 跑通 RAG 检索层。

为什么单独一个文件、默认跳过：真实检索要下载 80MB 的 embedding 模型，几十秒起步，
不适合塞进「每次 push 都要 3 秒内跑完」的主用例集。需要用开关显式打开：

    RUN_RAG_INTEGRATION=1 pytest -v tests/test_rag_integration.py

CI 里由 .github/workflows/rag-integration.yml 单独一个作业跑，不影响 api-test。
embedding 模型拉不下来时用例会 skip 而不是 fail——环境问题不该伪装成代码缺陷，
但也绝不会静默变成 green。

注意与 conftest 的 offline_env 打桩的关系：那个夹具是 autouse 的，会把 get_collection
替换成假实现。本文件的 real_collection 夹具在它之后执行，把真函数换回来。
"""

import os

import pytest

import server

# 在 conftest 打桩之前捕获真实函数引用
REAL_GET_COLLECTION = server.get_collection

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not os.getenv("RUN_RAG_INTEGRATION"),
        reason="真实检索集成用例，需 RUN_RAG_INTEGRATION=1 显式开启",
    ),
]


@pytest.fixture
def real_collection(monkeypatch):
    """把 conftest 里的假向量库换回真实现，并保证每个用例从干净状态开始。"""
    monkeypatch.setattr(server, "get_collection", REAL_GET_COLLECTION)
    monkeypatch.setattr(server, "_collection", None, raising=False)
    try:
        col = server.get_collection()
    except Exception as e:  # 模型下载失败 / 离网环境
        pytest.skip(f"ChromaDB embedding 不可用，跳过真实检索验证：{e}")
    assert col.count() > 0
    return col


# ---------------- 知识库加载 ----------------

def test_knowledge_loaded_from_rules_file():
    """server 里的 KNOWLEDGE 应来自同目录 rules.txt，而不是代码里那行兜底常量。"""
    docs = server.load_knowledge()
    assert len(docs) == 4
    assert server.RULES_PATH.name == "rules.txt"
    assert server.RULES_PATH.is_file(), "rules.txt 应随仓库一起提交"
    assert docs == server.KNOWLEDGE
    assert all(not d.startswith("#") for d in docs), "注释行不应进入知识库"
    assert "600" in docs[0] and "400" in docs[1]

    # 独立再读一遍磁盘文件，确认 KNOWLEDGE 真的是文件内容的解析结果（不是常量巧合）
    raw = server.RULES_PATH.read_text(encoding="utf-8")
    expected = [
        line.strip()
        for line in raw.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert server.KNOWLEDGE == expected
    assert len(expected) == 4


def test_load_knowledge_reads_file_content(tmp_path):
    """给个临时文件就必须读到它的内容——证明不是无论如何都返回内置常量。"""
    p = tmp_path / "rules.txt"
    p.write_text("# 这是注释，应被跳过\n第一条制度\n\n  第二条制度  \n", encoding="utf-8")
    assert server.load_knowledge(p) == ["第一条制度", "第二条制度"]


def test_missing_rules_file_falls_back(tmp_path):
    """rules.txt 丢失时必须退回内置资料，而不是让服务起不来。"""
    docs = server.load_knowledge(tmp_path / "not-exist.txt")
    assert docs == server.FALLBACK_KNOWLEDGE
    assert len(docs) == 4


# ---------------- 真实向量检索 ----------------

def test_real_retrieval_hits_expected_doc(real_collection):
    """上海出差住宿 → 必须命中一线城市 600 元那条，且不该只靠关键词匹配。"""
    ctx = server.retrieve("我明天要去上海出差，晚上住宿能报销多少？")
    assert "600" in ctx
    assert "一线城市" in ctx


def test_real_retrieval_returns_top_k(real_collection):
    ctx = server.retrieve("住宿标准")
    assert len(ctx.splitlines()) == server.TOP_K


def test_real_retrieval_keeps_prompt_contract(real_collection):
    """检索结果必须原样进入 Prompt 的【参考资料】，并带上防幻觉约束。"""
    ctx = server.retrieve("北京住宿标准是多少")
    prompt = server.build_prompt("北京住宿标准是多少", ctx)
    assert ctx in prompt
    assert "【参考资料】" in prompt
    assert "绝对不要自己编造" in prompt
    assert "禁止用你自己的常识补全或推测" in prompt


# ---------------- 距离阈值 ----------------

def test_threshold_rejects_everything_when_too_strict(real_collection, monkeypatch):
    """阈值调到 0 以上但极小 → 所有片段都超阈值 → 视为未检索到，返回空串。"""
    monkeypatch.setattr(server, "MAX_DISTANCE", 0.0001)
    assert server.retrieve("我去上海出差，住宿能报多少？") == ""


def test_threshold_disabled_returns_docs(real_collection, monkeypatch):
    monkeypatch.setattr(server, "MAX_DISTANCE", 0)
    assert server.retrieve("我去上海出差，住宿能报多少？") != ""


def test_threshold_filters_weak_matches(real_collection, monkeypatch):
    """阈值挡住弱相关片段：top2 里只应留下距离更近的那条或两条，且绝不超阈值。"""
    question = "我去上海出差，住宿能报多少？"
    col = server.get_collection()
    raw = col.query(query_texts=[question], n_results=server.TOP_K)
    best = raw["distances"][0][0]

    monkeypatch.setattr(server, "MAX_DISTANCE", best + 1e-6)  # 只放行最相关的那条
    ctx = server.retrieve(question)
    assert ctx == raw["documents"][0][0]
    assert len(ctx.splitlines()) == 1
