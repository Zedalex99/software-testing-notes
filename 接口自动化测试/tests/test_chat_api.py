"""
/chat 流式 RAG 接口自动化用例。

分层：
- 可用性：/health
- 检索层：检索结果是否进 Prompt、n_results 是否按配置下发、检索为空时的兜底文案
- 正常流：分片内容能拼成完整文本，Content-Type 为 text/plain
- 参数校验：空串、超长、缺字段、类型错误 → 422
- 上游异常：超时 → 504，限流 → 502，无 Key → 503
- 跨域：普通请求与 OPTIONS 预检都要带 CORS 头
- 联调：有真实 Key 时才跑（默认跳过）

全部用例默认不联网：向量库与上游都打桩，CI 里没有 Key 也能全绿。
"""

import httpx
import pytest
from openai import APITimeoutError, APIStatusError


# ---------------- 假客户端：模拟上游流式返回 ----------------

class _Delta:
    def __init__(self, content):
        self.content = content


class _Choice:
    def __init__(self, content):
        self.delta = _Delta(content)


class _Chunk:
    def __init__(self, content):
        self.choices = [_Choice(content)]


def make_fake_client(parts, captured=None):
    async def _stream():
        for p in parts:
            yield _Chunk(p)

    class _Completions:
        async def create(self, **kwargs):
            if captured is not None:
                captured.update(kwargs)
            return _stream()

    class _Chat:
        completions = _Completions()

    class _Client:
        chat = _Chat()

    return _Client()


def make_error_client(exc):
    class _Completions:
        async def create(self, **kwargs):
            raise exc

    class _Chat:
        completions = _Completions()

    class _Client:
        chat = _Chat()

    return _Client()


# ---------------- 可用性 ----------------

def test_health_returns_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


# ---------------- 检索层 ----------------

def test_retrieval_result_is_injected_into_prompt(client, monkeypatch, offline_env):
    import server

    captured = {}
    monkeypatch.setattr(server, "get_client", lambda: make_fake_client(["ok"], captured))

    client.post("/chat", json={"message": "去上海出差住宿能报多少"})

    prompt = captured["messages"][0]["content"]
    # 检索到的资料必须原样进 Prompt
    for doc in offline_env.docs:
        assert doc in prompt
    assert "去上海出差住宿能报多少" in prompt
    assert "绝对不要自己编造" in prompt
    assert "【参考资料】" in prompt


def test_retrieval_uses_configured_top_k(client, offline_env):
    client.post("/chat", json={"message": "住宿标准"})
    assert offline_env.last_query["n_results"] == 2
    assert offline_env.last_query["query_texts"] == ["住宿标准"]


def test_empty_retrieval_falls_back_to_explicit_marking(client, monkeypatch):
    import server

    empty = type("Empty", (), {"query": lambda self, **kw: {"documents": [[]]}})()
    monkeypatch.setattr(server, "get_collection", lambda: empty)

    captured = {}
    monkeypatch.setattr(server, "get_client", lambda: make_fake_client(["不知道"], captured))

    resp = client.post("/chat", json={"message": "公司年会在哪开"})

    assert resp.status_code == 200
    assert "未检索到任何相关资料" in captured["messages"][0]["content"]


# ---------------- 正常流式返回 ----------------

def test_chat_returns_plain_text_stream(client, monkeypatch):
    import server

    monkeypatch.setattr(server, "get_client", lambda: make_fake_client(["600", " 元"]))

    resp = client.post("/chat", json={"message": "上海住宿标准"})

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/plain")
    assert resp.text == "600 元"


def test_chat_empty_chunks_do_not_break_stream(client, monkeypatch):
    """上游偶发返回 delta.content 为 None，不能让前端收到 'None'。"""
    import server

    monkeypatch.setattr(server, "get_client", lambda: make_fake_client(["a", None, "b"]))

    resp = client.post("/chat", json={"message": "hi"})
    assert resp.status_code == 200
    assert resp.text == "ab"


# ---------------- 参数校验 ----------------

@pytest.mark.parametrize(
    "payload, note",
    [
        ({"message": ""}, "空字符串"),
        ({"message": "x" * 2001}, "超过 2000 字上限"),
        ({}, "缺少必填字段 message"),
        ({"message": 123}, "类型不是字符串"),
    ],
)
def test_chat_invalid_input_returns_422(client, payload, note):
    resp = client.post("/chat", json=payload)
    assert resp.status_code == 422, f"失败场景：{note}"


# ---------------- 上游异常 ----------------

def test_chat_upstream_timeout_returns_504(client, monkeypatch):
    import server

    exc = APITimeoutError(request=httpx.Request("POST", "https://api.deepseek.com"))
    monkeypatch.setattr(server, "get_client", lambda: make_error_client(exc))

    resp = client.post("/chat", json={"message": "hi"})
    assert resp.status_code == 504
    assert "超时" in resp.json()["detail"]


def test_chat_upstream_rate_limited_returns_502(client, monkeypatch):
    import server

    raw = httpx.Response(429, request=httpx.Request("POST", "https://api.deepseek.com"))
    exc = APIStatusError("rate limited", response=raw, body=None)
    monkeypatch.setattr(server, "get_client", lambda: make_error_client(exc))

    resp = client.post("/chat", json={"message": "hi"})
    assert resp.status_code == 502
    assert "429" in resp.json()["detail"]


def test_chat_missing_api_key_returns_503(client):
    # conftest 的 offline_env 已清掉 DEEPSEEK_API_KEY，这里直接验证 503
    resp = client.post("/chat", json={"message": "hi"})
    assert resp.status_code == 503
    assert "DEEPSEEK_API_KEY" in resp.json()["detail"]


# ---------------- 跨域 ----------------

def test_cors_header_on_normal_request(client):
    resp = client.get("/health", headers={"Origin": "http://127.0.0.1:5500"})
    assert resp.headers.get("access-control-allow-origin") == "*"


def test_cors_preflight_allows_post(client):
    resp = client.options(
        "/chat",
        headers={
            "Origin": "http://127.0.0.1:5500",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "*"


# ---------------- 联调用例（需要真实 Key） ----------------

@pytest.mark.live
@pytest.mark.skipif(
    not __import__("os").getenv("DEEPSEEK_API_KEY"),
    reason="未配置真实 DEEPSEEK_API_KEY，跳过联调用例",
)
def test_chat_live_stream(client):
    resp = client.post("/chat", json={"message": "去上海出差住宿标准是多少"})
    assert resp.status_code == 200
    assert len(resp.text) > 0