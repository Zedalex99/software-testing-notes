# 流式 AI 助手接口（FastAPI + pytest）

把 `调用API开发智能助手/chat_ai.py` 的命令行脚本重构为 HTTP 服务，并补齐三件原脚本缺的事：
**流式输出、跨域配置、接口自动化测试**。

配套 `index.html` 是一个极简前端，用 `fetch` + `ReadableStream` 把后端返回的流一段段追加到页面上，
做出「打字机」效果，可以直接验证流式是否真的生效。

## 目录结构

```
接口自动化测试/
├── server.py              # FastAPI 服务：/health、/chat（SSE 式流式返回）
├── index.html             # 前端打字机页面，open 它就能看到逐字输出
├── conftest.py            # pytest 夹具：TestClient、状态重置
├── pytest.ini             # 用例发现规则与自定义 marker
├── tests/
│   └── test_chat_api.py   # 14 条接口用例
├── requirements.txt
├── .env.example           # 环境变量模板，真实 Key 不进仓库
└── .gitignore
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

然后双击打开 `index.html`，输入问题就能看到逐字输出。接口文档在 http://127.0.0.1:8000/docs 。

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
| 正常流 | 多分片返回 | 200，`text/plain`，分片按序拼成完整文本 |
| 契约 | 发给模型的 messages 与 stream 参数 | `stream=True`，只含当前 user 消息 |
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

## 四个设计取舍（面试可以主动讲）

1. **先建立上游连接，再开始流式返回。** 如果 `await create(...)` 放在生成器里，
   鉴权失败或限流发生时响应头已经发出去了，前端拿到的是「200 + 半截内容」，
   非常难排查。把它提到前面，异常就能正常映射成 504 / 502。
2. **`allow_origins=["*"]` 时 `allow_credentials` 必须是 False。** CORS 规范不允许
   「通配来源 + 携带凭证」，两个都开浏览器会直接拒绝响应——这正是本地调试 CORS 报错的高频原因。
3. **Key 走环境变量，`.env` 进 `.gitignore`。** 写死在源码里的 Key 一旦推到公开仓库，
   几分钟内就会被爬虫扫走刷额度。仓库里只保留 `.env.example`。
4. **默认打桩、联调用例单独标记。** 全量用例不依赖网络和余额，CI 每次提交都能跑；
   真实链路用 `pytest -m live` 单独验证，避免「CI 因为没配 Key 全红」。

## 关于同步 / 异步

`/chat` 用的是 `async def` + `AsyncOpenAI`，这是流式场景的正确组合：等上游下一个分片时
会主动让出事件循环，多个用户同时提问不会互相排队。反例是 `async def` 里调同步的
`openai.OpenAI`，那样会阻塞事件循环。

## CI

仓库根目录 `.github/workflows/api-test.yml`，每次 push / PR 自动：
装依赖 → 跑 pytest → 上传 Allure 结果作为 artifact。没配 Secret 也能通过（联调用例自动跳过）。