"""
pytest 全局夹具。

- client：整套用例复用一个 TestClient；
- offline_env（autouse）：每个用例前清掉 DEEPSEEK_API_KEY、重置客户端缓存，
  并把向量库替换成假实现，保证用例不联网、不下载 embedding 模型、不受本机 .env 影响。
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


class FakeCollection:
    """假的 Chroma 集合：query 返回固定片段，并记录入参供断言复用。"""

    def __init__(self, docs=None):
        self.docs = (
            docs
            if docs is not None
            else ["一线城市住宿标准 600 元/天", "二线城市住宿标准 400 元/天"]
        )
        self.last_query = None

    def query(self, **kwargs):
        self.last_query = kwargs
        return {"documents": [self.docs]}

    def count(self):
        return len(self.docs)


@pytest.fixture(autouse=True)
def offline_env(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)

    import server

    monkeypatch.setattr(server, "_client", None, raising=False)
    monkeypatch.setattr(server, "_collection", None, raising=False)

    fake = FakeCollection()
    monkeypatch.setattr(server, "get_collection", lambda: fake)
    yield fake