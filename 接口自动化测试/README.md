# 接口自动化测试（FastAPI + pytest）

把 `调用API开发智能助手/chat_ai.py` 的命令行脚本重构成 HTTP 服务，并补齐原脚本缺失的
**入参校验、上游异常兜底、上下文窗口裁剪**，同时用 pytest 为这个服务建立接口自动化用例。

这份代码解决的是原项目的两个硬伤：接口只有 Swagger 截图没有代码；以及整个仓库没有一条 `assert`。

## 目录结构

```
接口自动化测试/
├── server.py              # FastAPI 服务：/health、/chat
├── conftest.py            # pytest 夹具：TestClient、模型打桩、假 Key
├── pytest.ini             # 用例发现规则与自定义 marker
├── tests/
│   └── test_chat_api.py   # 14 条接口用例（含参数化）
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
uvicorn server:app --reload --port 8000
```

打开 http://127.0.0.1:8000/docs 可直接调试接口。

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
| 正常 | `/chat` 正常提问 | 200，返回 status/reply/model |
| 契约 | system 人设固定在 messages 首位 | messages[0].role == system |
| 参数校验 | message 为空串 | 422 |
| 参数校验 | message 超过 2000 字 | 422 |
| 参数校验 | 缺少 message 字段 | 422 |
| 参数校验 | message 为数字类型 | 422 |
| 参数校验 | history.role 非法值 | 422 |
| 异常兜底 | 上游超时 | 504 |
| 异常兜底 | 上游 429 限流 | 502 |
| 异常兜底 | 未配置 API Key | 503 |
| 业务规则 | 历史超过 MAX_HISTORY | 只保留最近 N 条 |
| 业务规则 | 调用方伪造 system 消息 | 人设不被覆盖 |
| 联调 | 真实 Key 冒烟 | 200 且有回复（默认跳过） |

## 三个设计取舍（面试可以主动讲）

1. **默认打桩、联调用例单独标记。** 全量用例不依赖网络和余额，CI 里每次提交都能跑；
   真实链路用 `pytest -m live` 单独验证。避免"CI 因为没配 Key 全红"这种常见翻车。
2. **异常到状态码只映射一处。** 401 鉴权失败、429 限流、超时、连接失败都在 `call_llm` 里
   翻译成 5xx，不把上游原始报文透给调用方，避免泄露 Key 或内部信息。
3. **历史裁剪放在服务端做。** `chat_ai.py` 的 `messages` 列表会无限增长，对话越长 token 越贵、
   最终超出上下文窗口直接报错。这里在 `build_messages` 里只保留最近 N 条，并锁死 system 人设
   不被调用方覆盖（防止 prompt 注入改人设）。

## 关于同步 / 异步

`/chat` 用的是 `def` 而不是 `async def`。因为 openai 客户端是同步的，如果写成
`async def` 直接调用，会阻塞事件循环、并发请求互相排队。写成 `def` 后 FastAPI 会自动丢进
线程池执行。要做高并发应换成 `AsyncOpenAI` + `async def`。

## CI

仓库根目录 `.github/workflows/api-test.yml`，每次 push / PR 自动：
装依赖 → 跑 pytest → 上传 Allure 结果作为 artifact。没有配置 Secret 也能通过（联调用例自动跳过）。