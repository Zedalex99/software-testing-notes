"""
流式 AI 接口（FastAPI + DeepSeek 流式输出 + 跨域配置）

相比命令行版 chat_ai.py 的升级点：
1. 用 AsyncOpenAI + StreamingResponse 做流式输出，前端能一段一段地「打字」；
2. 加 CORS，允许 index.html 这类静态页面跨域调用；
3. API Key 从环境变量读，不写死在源码里——写死的 Key 一旦推到 GitHub，
   会被爬虫在几分钟内扫走并刷光额度。
"""

import os

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI
from pydantic import BaseModel, Field

load_dotenv()

MODEL_NAME = os.getenv("LLM_MODEL", "deepseek-chat")
API_BASE = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
REQUEST_TIMEOUT = 30  # 秒

app = FastAPI(title="我的第一个AI接口")

# 1. 跨域配置（解决 F12 里的红字报错）
# 注意：allow_origins=["*"] 时 allow_credentials 必须是 False。
# CORS 规范不允许「通配来源 + 携带凭证」同时存在，否则浏览器会直接拒绝这个响应。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

_client = None


def get_client() -> AsyncOpenAI:
    """惰性初始化：缺少 Key 时返回明确的 503，而不是服务启动即崩。"""
    global _client
    if _client is None:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise HTTPException(status_code=503, detail="服务未配置 DEEPSEEK_API_KEY")
        _client = AsyncOpenAI(api_key=api_key, base_url=API_BASE)
    return _client


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "model": MODEL_NAME,
        "api_key_configured": bool(os.getenv("DEEPSEEK_API_KEY")),
    }


@app.post("/chat")
async def chat_with_ai(request: ChatRequest):
    # 先把上游连接建好，再开始流式返回。
    # 这样超时、限流、Key 失效能直接回 5xx，
    # 而不是先给前端一个 200，再吐半截内容让人以为成功了。
    try:
        response = await get_client().chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": request.message}],
            stream=True,
            timeout=REQUEST_TIMEOUT,
        )
    except APITimeoutError:
        raise HTTPException(status_code=504, detail="上游模型响应超时，请稍后重试")
    except APIConnectionError:
        raise HTTPException(status_code=502, detail="无法连接上游模型服务")
    except APIStatusError as e:
        # 401 鉴权失败 / 429 限流 / 余额不足都走这里，不把上游原始报文透给前端
        raise HTTPException(status_code=502, detail=f"上游模型返回异常状态：{e.status_code}")

    async def generate():
        async for chunk in response:
            content = chunk.choices[0].delta.content
            if content:
                yield content

    # 2. 必须要有这一行！把生成器包装成流式返回
    return StreamingResponse(generate(), media_type="text/plain")


# 3. 开机键
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)