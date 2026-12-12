"""
AI 助手后端服务（FastAPI 版）

把 调用API开发智能助手/chat_ai.py 的单机脚本重构成可被外部调用的 HTTP 接口，
并补上原脚本缺的三件事：入参校验、上游异常兜底、上下文窗口裁剪。

启动：
    uvicorn server:app --reload --port 8000
接口文档：
    http://127.0.0.1:8000/docs
"""

import os
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI
from pydantic import BaseModel, Field

MODEL_NAME = os.getenv("LLM_MODEL", "deepseek-chat")
API_BASE = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "10"))   # 最多携带最近 N 条历史消息
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "512"))    # 限制单次生成长度，控制成本
MAX_INPUT_LEN = 2000                                # 单条输入上限，防止超长 prompt 打空余额
REQUEST_TIMEOUT = 30                                # 秒

SYSTEM_PROMPT = "你是一个专业的软件测试工程师助理，说话简洁硬核。"

app = FastAPI(title="AI 助手接口", version="1.0.0")

_client: Optional[OpenAI] = None


def get_client() -> OpenAI:
    """惰性初始化客户端：缺少 Key 时返回明确的 503，而不是服务启动即崩。"""
    global _client
    if _client is None:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise HTTPException(status_code=503, detail="服务未配置 DEEPSEEK_API_KEY")
        _client = OpenAI(api_key=api_key, base_url=API_BASE)
    return _client


class Message(BaseModel):
    role: str = Field(..., pattern="^(system|user|assistant)$")
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=MAX_INPUT_LEN)
    history: List[Message] = Field(default_factory=list)


class ChatResponse(BaseModel):
    status: str
    reply: str
    model: str
    used_messages: int


def build_messages(message: str, history: List[Message]) -> list:
    """裁剪历史并追加当前输入。

    1. 只保留最近 MAX_HISTORY 条，避免对话越长 token 越贵，最终撑爆模型上下文窗口；
    2. 人设固定在首位，且不接受调用方传入的 system 消息覆盖它。
    """
    recent = [m.model_dump() for m in history if m.role != "system"][-MAX_HISTORY:]
    return (
        [{"role": "system", "content": SYSTEM_PROMPT}]
        + recent
        + [{"role": "user", "content": message}]
    )


def call_llm(messages: list) -> tuple:
    """调用大模型，返回 (回复文本, 实际发送的消息条数)。

    单独抽成函数，便于测试时打桩，也让异常到 HTTP 状态码的映射只写一处。
    """
    try:
        resp = get_client().chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            max_tokens=MAX_TOKENS,
            timeout=REQUEST_TIMEOUT,
        )
    except APITimeoutError:
        raise HTTPException(status_code=504, detail="上游模型响应超时，请稍后重试")
    except APIConnectionError:
        raise HTTPException(status_code=502, detail="无法连接上游模型服务")
    except APIStatusError as e:
        # 401 鉴权失败 / 429 限流 / 余额不足都走这里，不把上游原始报文透给调用方
        raise HTTPException(status_code=502, detail=f"上游模型返回异常状态：{e.status_code}")

    return resp.choices[0].message.content, len(messages)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model": MODEL_NAME,
        "api_key_configured": bool(os.getenv("DEEPSEEK_API_KEY")),
    }


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    messages = build_messages(req.message, req.history)
    reply, used = call_llm(messages)
    return ChatResponse(
        status="success",
        reply=reply,
        model=MODEL_NAME,
        used_messages=used,
    )