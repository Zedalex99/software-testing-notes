"""
pytest 全局夹具。

设计要点：
- client：整套用例复用一个 TestClient，避免每个用例重复构造应用；
- fake_llm：默认把大模型调用打桩，CI 里没有 API Key 也能跑全量用例，
  同时能断言「实际发给模型的 messages 长什么样」。
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    import server

    with TestClient(server.app) as c:
        yield c


@pytest.fixture
def fake_llm(monkeypatch):
    """把 call_llm 替换成假实现，返回的 dict 用于断言实际入参。"""
    import server

    captured = {}

    def _fake(messages):
        captured["messages"] = messages
        return "这是桩返回的回复", len(messages)

    monkeypatch.setattr(server, "call_llm", _fake)
    return captured


@pytest.fixture
def api_key(monkeypatch):
    """给需要构造真实客户端的用例准备一个假 Key，避免真的发起网络请求。"""
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test-not-real")
    import server

    monkeypatch.setattr(server, "_client", None, raising=False)