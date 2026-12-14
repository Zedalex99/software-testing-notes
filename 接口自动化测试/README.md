# RAG 智能助手接口（FastAPI + ChromaDB + pytest）

一个带**向量检索**的 RAG 服务：用户提问 → ChromaDB 检索最相关片段 → 拼进 Prompt → 大模型基于资料流式作答。
配套 `index.html` 是极简前端，用 `fetch` + `ReadableStream` 把返回的流逐字渲染出来。

这个模块解决的是原学习脚本的三个硬伤：接口只有截图没有代码、没有一条自动化用例、
以及 Key 与跨域这类工程细节的坑没人踩过记录。

## 目录结构

```
接口自动化测试/
├── server.py              # FastAPI 服务：/health、/chat（RAG 检索 + 流式返回）
├── index.html             # 前端打字机页面，打开即可验证流式效果
├── test_rag.py            # 向量库最小可运行 demo：灌数据 + 检索，单独跑
├── conftest.py            # pytest 夹具：TestClient、向量库与上游打桩
├── pytest.ini             # 用例发现规则与自定义 marker
├── tests/
│   └── test_chat_api.py   # 16 条接口用例
├── requirements.txt
├── .env.example           # 环境变量模板，真实 Key 不进仓库
└── .gitignore
```

## RAG 链路

```
用户提问
  └→ get_collection().query(query_texts=[问题], n_results=2)   向量检索
       └→ build_prompt(问题, 检索到的片段)                      拼装参考资料
            └→ AsyncOpenAI(stream=True) → StreamingResponse      流式作答
```

`test_rag.py` 可以单独跑，用来观察检索效果本身（不调用大模型、不花钱）：

```bash
python test_rag.py
# 提问「我明天要去上海出差，晚上住宿能报销多少？」
# 会命中「一线城市住宿标准 600 元/天」这条，虽然句子里没有「一线城市」原词
```

## 快速开始

```bash
cd 接口自动化测试
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

copy .env.example .env            # 填入 DEEPSEEK_API_KEY
python server.py                  # 等价于 uvicorn server:app --reload --port 8000
```

首次启动会下载 ChromaDB 的默认 embedding 模型（约 80 MB），之后走本地缓存。
接口文档在 http://127.0.0.1:8000/docs 。

## 跑用例

```bash
pytest                                  # 全量（默认跳过联调用例，无需 Key）
pytest -m live                          # 带真实 Key 的联调冒烟
pytest --alluredir=allure-results       # 生成 Allure 数据
allure serve allure-results
```

## 用例覆盖矩阵

| 分类 | 场景 | 期望结果 |
| --- | --- | --- |
| 可用性 | `/health` | 200，status=ok |
| 检索层 | 检索到的片段 | 原样出现在 Prompt 的【参考资料】区 |
| 检索层 | `n_results` 与检索关键词 | 按配置下发，问题原样作为 query |
| 检索层 | 检索结果为空 | Prompt 标注「未检索到任何相关资料」，不留白 |
| 正常流 | 多分片返回 | 200，`text/plain`，分片按序拼成完整文本 |
| 健壮性 | 上游返回 `delta.content` 为 None 的空分片 | 流不中断，不出现 "None" |
| 参数校验 | message 为空串 | 422 |
| 参数校验 | message 超过 2000 字 | 422 |
| 参数校验 | 缺少 message 字段 | 422 |
| 参数校验 | message 为数字类型 | 422 |
| 异常兜底 | 上游超时 | 504 |
| 异常兜底 | 上游 429 限流 | 502 |
| 异常兜底 | 未配置 API Key | 503 |
| 跨域 | 普通请求带 Origin | 返回 `access-control-allow-origin: *` |
| 跨域 | OPTIONS 预检 | 200，允许 POST |
| 联调 | 真实 Key 冒烟 | 200 且有内容（默认跳过） |

## 五个设计取舍（面试可以主动讲）

1. **检索和上游连接都在流开始之前完成。** 如果放在生成器里，鉴权失败或限流发生时响应头
   已经发出去了，前端拿到的是「200 + 半截内容」，非常难排查。提到前面才能正常返回 5xx。
2. **Prompt 里必须给检索为空留兜底文案。** 否则模型看到空的【参考资料】，大概率开始自由发挥——
   这正是 RAG 幻觉的主要来源。这里显式写入「未检索到任何相关资料」，并约束「绝对不要自己编造」。
3. **`allow_origins=["*"]` 时 `allow_credentials` 必须是 False。** CORS 规范不允许
   「通配来源 + 携带凭证」，两个都开浏览器会直接拒绝响应——本地调试 CORS 报错的高频原因。
4. **向量库与客户端都做惰性初始化。** 导入模块时不建表、不下载 embedding 模型，
   测试才能秒级跑完；也让 `get_collection` / `get_client` 可以被测试直接替换。
5. **默认打桩、联调用例单独标记。** 全量用例不依赖网络、向量模型和账户余额，
   CI 每次提交都能跑；真实链路用 `pytest -m live` 单独验证。

## 关于同步 / 异步

`/chat` 用的是 `async def` + `AsyncOpenAI`：等上游下一个分片时会主动让出事件循环，
多个用户同时提问不会互相排队。反例是 `async def` 里调同步的 `openai.OpenAI`，那样会阻塞事件循环。

`retrieve()` 里的 `collection.query()` 目前是同步调用，量小可接受；面试被问「怎么扛高并发」
就答：向量库查询放进线程池（`run_in_threadpool`）或换异步客户端。

## CI

仓库根目录 `.github/workflows/api-test.yml`，每次 push / PR 自动：
装依赖 → 跑 pytest → 上传 Allure 结果作为 artifact。没配 Secret 也能通过（联调用例自动跳过）。