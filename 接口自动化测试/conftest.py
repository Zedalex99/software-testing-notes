"""
pytest 全局夹具。

- client：整套用例复用一个 TestClient；
- reset_state（autouse）：每个用例前清掉 DEEPSEEK_API_KEY 和已缓存的客户端，
  保证用例不会误打到真实上游接口，也不受本机 .env 影响。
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


@pytest.fixture(autouse=True)
def reset_state(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)

    import server

    monkeypatch.setattr(server, "_client", None, raising=False)
    yield