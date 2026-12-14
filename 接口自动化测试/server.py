"""
RAG 智能助手（FastAPI + ChromaDB 向量检索 + DeepSeek 流式输出）

链路：用户提问 → 向量库检索最相关片段 → 拼进 Prompt → 大模型基于资料作答。

三个关键点：
1. Key 从环境变量读，不写死在源码里——写死的 Key 推到公开仓库几分钟就会被扫走；
2. 检索与上游连接都放在流式响应开始之前，超时/限流/鉴权失败才能正确返回 5xx；
3. 向量库惰性初始化，导入本模块时不建表、不下载 embedding 模型。
"""

import os

import chromadb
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
COLLECTION_NAME = "company_rules"
TOP_K = int(os.getenv("RAG_TOP_K", "2"))   # 每次检索几条资料
REQUEST_TIMEOUT = 30

# 模拟从公司制度 PDF 里切出来的片段
KNOWLEDGE = [
    "出差去北京、上海、广州、深圳等一线城市，住宿标准为每天 600 元。",
    "出差去二线及以下城市，住宿标准为每天 400 元。",
    "乘坐高铁出差必须购买二等座，飞机购买经济舱。",
    "公司食堂周一中午提供红烧肉，周五下午茶是奶茶。",
]

app = FastAPI(title="我的RAG智能助手")

# 1. 跨域配置
# allow_origins 通配时 allow_credentials 必须是 False，否则浏览器会拒绝这个响应
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

_client = None
_collection = None


def get_client() -> AsyncOpenAI:
    """惰性初始化：缺少 Key 时返回明确的 503，而不是服务启动即崩。"""
    global _client
    if _client is None:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise HTTPException(status_code=503, detail="服务未配置 DEEPSEEK_API_KEY")
        _client = AsyncOpenAI(api_key=api_key, base_url=API_BASE)
    return _client


def get_collection():
    """惰性初始化向量库：首次调用才建集合、灌资料，避免导入即触发模型下载。"""
    global _collection
    if _collection is None:
        chroma = chromadb.Client()
        col = chroma.get_or_create_collection(name=COLLECTION_NAME)
        if col.count() == 0:
            col.add(documents=KNOWLEDGE, ids=[f"id{i + 1}" for i in range(len(KNOWLEDGE))])
        _collection = col
    return _collection


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


def retrieve(question: str) -> str:
    """去向量库找最相关的几条，拼成参考资料；没检索到就返回空串。"""
    results = get_collection().query(query_texts=[question], n_results=TOP_K)
    docs = results.get("documents") or [[]]
    if not docs or not docs[0]:
        return ""
    return "\n".join(docs[0])


def build_prompt(question: str, context: str) -> str:
    """防幻觉 Prompt：资料为空或答不出时必须明确拒答，不允许自由发挥。"""
    material = context or "（未检索到任何相关资料）"
    return (
        "你是一个公司行政助理。请严格根据以下【参考资料】回答用户的问题。\n"
        "如果参考资料中没有相关信息，请直接回答“抱歉，我查不到相关信息”，绝对不要自己编造。\n\n"
        f"【参考资料】：\n{material}\n\n"
        f"【用户问题】：\n{question}\n"
    )


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "model": MODEL_NAME,
        "collection": COLLECTION_NAME,
        "api_key_configured": bool(os.getenv("DEEPSEEK_API_KEY")),
    }


@app.post("/chat")
async def chat_with_ai(request: ChatRequest):
    # 检索与上游连接都放在流开始之前：
    # 这样超时、限流、鉴权失败能直接回 5xx，而不是先给前端 200 再吐半截内容。
    context = retrieve(request.message)
    prompt = build_prompt(request.message, context)

    try:
        response = await get_client().chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            stream=True,
            timeout=REQUEST_TIMEOUT,
        )
    except APITimeoutError:
        raise HTTPException(status_code=504, detail="上游模型响应超时，请稍后重试")
    except APIConnectionError:
        raise HTTPException(status_code=502, detail="无法连接上游模型服务")
    except APIStatusError as e:
        # 401 鉴权失败 / 429 限流 / 余额不足都走这里
        raise HTTPException(status_code=502, detail=f"上游模型返回异常状态：{e.status_code}")

    async def generate():
        async for chunk in response:
            content = chunk.choices[0].delta.content
            if content:
                yield content

    return StreamingResponse(generate(), media_type="text/plain")


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)