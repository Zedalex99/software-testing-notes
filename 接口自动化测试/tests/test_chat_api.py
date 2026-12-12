"""
/chat 流式接口自动化用例。

分层：
- 可用性：/health
- 正常流：分片内容能拼成完整文本，Content-Type 为 text/plain
- 参数校验：空串、超长、缺字段 → 422
- 上游异常：超时 → 504，限流 → 502，无 Key → 503
- 跨域：普通请求与 OPTIONS 预检都要带 CORS 头
- 联调：有真实 Key 才跑（默认跳过）

全部用例默认不联网：上游用假客户端打桩，CI 里没有 Key 也能全绿。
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


def make_fake_client(parts):
    """返回一个假的 AsyncOpenAI 客户端，create() 给出可被 async for 迭代的分片流。"""

    async def _stream():
        for p in parts:
            yield _Chunk(p)

    class _Completions:
        async def create(self, **kwargs):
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


# ---------------- 正常流式返回 ----------------

def test_chat_returns_plain_text_stream(client, monkeypatch):
    import server

    monkeypatch.setattr(server, "get_client", lambda: make_fake_client(["你", "好", "，测试"]))

    resp = client.post("/chat", json={"message": "说出三个字"})

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/plain")
    # 分片按顺序拼接，顺序不能乱、内容不能丢
    assert resp.text == "你好，测试"


def test_chat_sends_user_message_to_model(client, monkeypatch):
    import server

    captured = {}

    def _factory():
        class _Completions:
            async def create(self, **kwargs):
                captured.update(kwargs)

                async def _stream():
                    yield _Chunk("ok")

                return _stream()

        class _Chat:
            completions = _Completions()

        class _Client:
            chat = _Chat()

        return _Client()

    monkeypatch.setattr(server, "get_client", _factory)

    client.post("/chat", json={"message": "什么是等价类划分"})

    assert captured["stream"] is True
    assert captured["messages"] == [{"role": "user", "content": "什么是等价类划分"}]


def test_chat_empty_chunks_do_not_break_stream(client, monkeypatch):
    """上游偶尔会返回 delta.content 为 None 的空分片，不能让前端收到 'None'。"""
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
    # conftest 的兜底夹具已清掉 DEEPSEEK_API_KEY，这里直接验证 503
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
    resp = client.post("/chat", json={"message": "用一句话说明什么是边界值分析"})
    assert resp.status_code == 200
    assert len(resp.text) > 0