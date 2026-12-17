"""
RAG 智能助手（FastAPI + ChromaDB 向量检索 + DeepSeek 流式输出）

链路：用户提问 → 向量库检索最相关片段 → 拼进 Prompt → 大模型基于资料作答。

四个关键点：
1. Key 从环境变量读，不写死在源码里——写死的 Key 推到公开仓库几分钟就会被扫走；
2. 检索与上游连接都放在流式响应开始之前，超时/限流/鉴权失败才能正确返回 5xx；
3. 向量库惰性初始化，导入本模块时不建表、不下载 embedding 模型；
4. 知识库优先读同目录 rules.txt，读不到退回内置 FALLBACK_KNOWLEDGE——
   文件缺失不该让服务起不来，也不该让 CI 变红。
"""

import os
from pathlib import Path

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

# 距离阈值：0 或不设 = 不启用（原因见 README「距离阈值实测」一节）。
# Chroma 默认度量下，同一批资料「相关」与「不相关」的距离区间会重叠，
# 贸然开阈值会把该答的问题也拒掉，所以默认关闭，按需在 .env 里开。
MAX_DISTANCE = float(os.getenv("RAG_MAX_DISTANCE", "0") or 0)

# 知识库文件：默认取 server.py 同目录的 rules.txt，可用 RAG_RULES_PATH 覆盖
RULES_PATH = Path(
    os.getenv("RAG_RULES_PATH") or Path(__file__).resolve().parent / "rules.txt"
)

# rules.txt 缺失时的兜底资料（内容与 rules.txt 一致）
FALLBACK_KNOWLEDGE = [
    "出差去北京、上海、广州、深圳等一线城市，住宿标准为每天 600 元。",
    "出差去二线及以下城市，住宿标准为每天 400 元。",
    "乘坐高铁出差必须购买二等座，飞机购买经济舱。",
    "公司食堂周一中午提供红烧肉，周五下午茶是奶茶。",
]


def load_knowledge(path: Path = RULES_PATH) -> list:
    """按行读取知识库；一行一条片段，空行与 # 注释跳过；读不到就用内置资料。"""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return list(FALLBACK_KNOWLEDGE)
    docs = [
        line.strip()
        for line in raw.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    return docs or list(FALLBACK_KNOWLEDGE)


KNOWLEDGE = load_knowledge()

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
    """去向量库找最相关的几条，拼成参考资料；没检索到就返回空串。

    阈值逻辑：MAX_DISTANCE > 0 且检索结果带 distances 时，只保留距离不超过阈值的片段。
    如果全部超阈值，视为「没查到」——宁可返回空，也不把不相关的 top-k 硬塞给模型。
    distances 缺失（例如测试里的假集合）时不做过滤，避免把桩数据误杀。
    """
    results = get_collection().query(query_texts=[question], n_results=TOP_K)

    docs = (results.get("documents") or [[]])[0]
    if not docs:
        return ""

    distances = (results.get("distances") or [None])[0]
    if MAX_DISTANCE > 0 and distances:
        docs = [
            doc
            for doc, dist in zip(docs, distances)
            if dist is not None and dist <= MAX_DISTANCE
        ]

    return "\n".join(docs)


def build_prompt(question: str, context: str) -> str:
    """防幻觉 Prompt：资料为空或答不出时必须明确拒答，不允许自由发挥。"""
    material = context or "（未检索到任何相关资料）"
    return (
        "你是一个公司行政助理。请严格根据以下【参考资料】回答用户的问题。\n"
        "如果参考资料中没有相关信息，请直接回答“抱歉，我查不到相关信息”，绝对不要自己编造。\n"
        "禁止用你自己的常识补全或推测；宁可拒答，也不要给一个看起来合理的错误答案。\n\n"
        f"【参考资料】：\n{material}\n\n"
        f"【用户问题】：\n{question}\n"
    )


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "model": MODEL_NAME,
        "collection": COLLECTION_NAME,
        "docs": len(KNOWLEDGE),
        "knowledge_file": RULES_PATH.name if RULES_PATH.is_file() else "内置兜底",
        "top_k": TOP_K,
        "max_distance": MAX_DISTANCE,
        "api_key_configured": bool(os.getenv("DEEPSEEK_API_KEY")),
    }


@app.post("/chat")
async def chat_with_ai(request: ChatRequest):
    # 检索与上游连接都放在流开始之前：
    # 这样超时、限流、鉴权失败能直接回 5xx，而不是先给前端 200 再吐半截内容。
    context = retrieve(request.message)
    prompt = build_prompt(request.message, context)
    if os.getenv("RAG_DEBUG"):
        print(f"\n【检索到的资料】\n{context or '（无）'}\n")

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
