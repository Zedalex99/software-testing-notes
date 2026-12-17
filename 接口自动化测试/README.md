# RAG 智能助手接口（FastAPI + ChromaDB + pytest）

一个带**向量检索**的 RAG 服务：用户提问 → ChromaDB 检索最相关片段 → 拼进 Prompt → 大模型基于资料流式作答。
配套 `index.html` 是极简前端，用 `fetch` + `ReadableStream` 把返回的流逐字渲染出来。

这个模块解决的是原学习脚本的三个硬伤：接口只有截图没有代码、没有一条自动化用例、
以及 Key 与跨域这类工程细节的坑没人踩过记录。

## 目录结构

```
接口自动化测试/
├── server.py              # FastAPI 服务：/health、/chat（RAG 检索 + 流式返回）
├── rules.txt              # 知识库原文，一行一条，server 启动时按行读入
├── index.html             # 前端打字机页面，打开即可验证流式效果
├── test_rag.py            # 向量库最小可运行 demo：灌数据 + 检索，单独跑
├── conftest.py            # pytest 夹具：TestClient、向量库与上游打桩
├── pytest.ini             # 用例发现规则与自定义 marker（live / integration）
├── tests/
│   ├── test_chat_api.py        # 16 条离线接口用例（默认全跑）
│   └── test_rag_integration.py # 9 条真实检索集成用例（默认跳过）
├── requirements.txt
├── .env.example           # 环境变量模板，真实 Key 不进仓库
└── .gitignore
```

## RAG 链路

```
rules.txt（一行一条片段）
  └→ load_knowledge() 读入 → 首次调用时灌进 ChromaDB           知识库
用户提问
  └→ get_collection().query(query_texts=[问题], n_results=2)   向量检索
       └→ 距离阈值过滤（RAG_MAX_DISTANCE，默认关闭）            宁空勿错
            └→ build_prompt(问题, 检索到的片段)                  拼装参考资料
                 └→ AsyncOpenAI(stream=True) → StreamingResponse  流式作答
```

`rules.txt` 缺失时 `load_knowledge()` 退回代码里的 `FALLBACK_KNOWLEDGE`，
所以文件被误删不会导致服务起不来，CI 也不会红。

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
pytest                                  # 全量离线用例（默认跳过联调与集成，无需 Key）
pytest -m live                          # 带真实 Key 的联调冒烟
RUN_RAG_INTEGRATION=1 pytest tests/test_rag_integration.py   # 真实向量检索（Windows: $env:RUN_RAG_INTEGRATION=1）
pytest --alluredir=allure-results       # 生成 Allure 数据
allure serve allure-results
```

为什么真实检索单独切开：它要加载 80MB embedding 模型，3 秒起步，
而主用例集要求「不联网、不下载模型、秒级跑完」。两者混在一起，
CI 会变成「今天绿明天红」的玄学。

## 用例覆盖矩阵

| 分类 | 场景 | 期望结果 |
| --- | --- | --- |
| 可用性 | `/health` | 200，status=ok |
| 检索层 | 检索到的片段 | 原样出现在 Prompt 的【参考资料】区 |
| 检索层 | `n_results` 与检索关键词 | 按配置下发，问题原样作为 query |
| 检索层 | 检索结果为空 | Prompt 标注「未检索到任何相关资料」，不留白 |
| 检索层 | 距离全部超阈值 | 视为未检索到，返回空串，不把不相关片段硬塞进 Prompt |
| 知识库 | `rules.txt` 存在 | 按行读入，空行与 `#` 注释跳过 |
| 知识库 | `rules.txt` 缺失 | 退回内置 `FALLBACK_KNOWLEDGE`，服务照常启动 |
| 真实检索 | 真实 ChromaDB 打桩外验证 | 上海出差住宿命中「一线城市 600 元」（集成用例，默认跳过） |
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

## 距离阈值实测（为什么默认关闭）

`retrieve()` 支持按距离过滤：`RAG_MAX_DISTANCE > 0` 时，只保留距离不超过阈值的片段，
全部超阈值就返回空串，让 Prompt 走「查不到」分支。但**默认值是 0（不启用）**，原因来自实测：

| 提问 | 最相关片段的距离 | 该片段的距离 | 判定 |
| --- | --- | --- | --- |
| 北京住宿标准是多少 | 0.462（一线城市 600） | 0.684（二线城市 400） | 相关，命中 |
| 我去上海出差，住宿能报多少 | 0.622（一线城市 600） | 0.667（二线城市 400） | 相关，命中 |
| 公司买电脑能报销吗 | 0.342（**食堂红烧肉**） | 1.101（高铁二等座） | **不相关，但距离更小** |
| 公司年会在哪开 | 0.450（**食堂红烧肉**） | 1.073（高铁二等座） | **不相关，但距离更小** |

结论很直接：知识库外的问题（买电脑、年会在哪开）拿到的最近距离是 0.34，
反而比合法问题（北京住宿 0.46、上海住宿 0.62）更小。也就是说相关与不相关的距离区间**互相重叠**，
不存在一个能把两者切开的阈值——设 0.4 会拒掉上海住宿的正常提问，设 0.3 又放过所有无关问题。

根因不是阈值这个思路错，是 Chroma 默认的 `all-MiniLM-L6-v2` 是英文模型，中文语义分辨力差
（「红烧肉什么时候有」甚至把它自己那条排到第 3 位，被「高铁二等座」压住）。
所以现在的分工是：**阈值机制保留但默认关闭，拒答的主力交给 Prompt**；等换成中文向量模型
（如 `bge-small-zh`）后再开阈值才真能起作用，届时从 0.5 左右开始调。

这段实测数据是面试里比「我加了阈值」更值钱的东西：说明测过、知道边界在哪、没把没验证的开关默认打开。

## 七个设计取舍（面试可以主动讲）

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
6. **知识库外置成 `rules.txt`，但保留兜底常量。** 资料改动不用动代码，
   编辑文本就能生效；文件丢失又退回内置资料，不会因为少一个文件把服务搞挂。
7. **防幻觉 Prompt 写三层约束。** 指定资料范围 → 给出固定拒答话术 → 禁止用常识补全，
   最后再补一句「宁可拒答，也不要给看起来合理的错误答案」。三层是给模型三个不同的抓手，
   只写一句「不要编造」，模型很容易理解成「不要编得太明显」。

## 关于同步 / 异步

`/chat` 用的是 `async def` + `AsyncOpenAI`：等上游下一个分片时会主动让出事件循环，
多个用户同时提问不会互相排队。反例是 `async def` 里调同步的 `openai.OpenAI`，那样会阻塞事件循环。

`retrieve()` 里的 `collection.query()` 目前是同步调用，量小可接受；面试被问「怎么扛高并发」
就答：向量库查询放进线程池（`run_in_threadpool`）或换异步客户端。

## CI

两个作业各管一段，互不拖累：

| 工作流 | 跑什么 | 特点 |
| --- | --- | --- |
| `.github/workflows/api-test.yml` | `pytest --alluredir=allure-results` | 全离线，不联网、不下模型，秒级；上传 Allure artifact |
| `.github/workflows/rag-integration.yml` | `RUN_RAG_INTEGRATION=1 pytest tests/test_rag_integration.py` | 真跑 ChromaDB + embedding；模型拉不下来时 skip 而非 fail |

没配任何 Secret 也能全绿（联调用例自动跳过）。测试总数：16 条离线 + 9 条集成，
默认跑 `pytest` 是 **15 passed / 10 skipped**（联调 1 条 + 集成 9 条被跳过）。