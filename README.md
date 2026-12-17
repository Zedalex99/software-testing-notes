# software-testing-notes

[![api-test](https://github.com/Zedalex99/software-testing-notes/actions/workflows/api-test.yml/badge.svg)](https://github.com/Zedalex99/software-testing-notes/actions/workflows/api-test.yml)
[![rag-integration](https://github.com/Zedalex99/software-testing-notes/actions/workflows/rag-integration.yml/badge.svg)](https://github.com/Zedalex99/software-testing-notes/actions/workflows/rag-integration.yml)
[![ai-eval](https://github.com/Zedalex99/software-testing-notes/actions/workflows/ai-eval.yml/badge.svg)](https://github.com/Zedalex99/software-testing-notes/actions/workflows/ai-eval.yml)

软件测试求职作品集。不是理论笔记，每个目录都是能跑、能复现的实操记录。

主线是一条从「看得见」到「测得住」的能力路径：

> **抓包与协议 → 接口工具/断言 → Pytest 自动化 + CI → FastAPI 后端靶场
> → RAG 知识库与防幻觉 → Multi-Agent 协作与工具安全校验 → AI 自动化评测**

前四段是传统测试的根，后三段是针对 AI 系统的专门测法。顺序不是随便排的：
不会抓包就看不懂接口在传什么，不会断言就写不出用例，不会自己写服务就猜不到该往哪里下刀，
不懂 LLM 的不确定性就测不动 AI 应用。

## 能力路径与目录对应

| # | 能力 | 目录 | 关键点 |
| --- | --- | --- | --- |
| 1 | 抓包与协议 | [Fiddler抓包实战](./Fiddler抓包实战) | 手机流量代理、根证书解密 HTTPS、断点篡改参数，判断问题出在前端还是接口 |
| 2 | 接口工具/断言 | [Apifox测试](./Apifox测试) | JSONPath 断言、环境变量参数化、多城市数据切换，把手工调试固化成可重复用例 |
| 3 | Pytest 自动化 + CI | [接口自动化测试](./接口自动化测试) | 夹具管理、参数化、上游打桩、Allure 报告、GitHub Actions 每次 push 自动跑 |
| 4 | FastAPI 后端靶场 | [接口自动化测试](./接口自动化测试) · [调用API开发智能助手](./调用API开发智能助手) · [FastAPI接口测试](./FastAPI接口测试) | 从命令行脚本到 Web 服务：Pydantic 校验、CORS、401/429/超时兜底、流式输出 |
| 5 | RAG 知识库与防幻觉 | [接口自动化测试](./接口自动化测试) | `rules.txt` 按行读入 ChromaDB，检索片段拼进 Prompt；防幻觉三层约束，距离阈值可配（实测后默认关） |
| 6 | Multi-Agent 协作与工具安全校验 | [AI应用与评测](./AI应用与评测) | 三个角色互相评审打回；工具侧做路径穿越、长度上限、后缀白名单的边界防御 |
| 7 | AI 自动化评测 | [AI应用与评测](./AI应用与评测) | `assert ==` 失效后怎么测：输出契约正则、注入检测、LLM 裁判四维打分 |

另有一个辅助目录 [Ai工具提效](./Ai工具提效)：用 Coze 搭「测试用例生成助手」，把等价类、边界值写成 Prompt 约束。

## 核心模块一：接口自动化测试

一个带**向量检索（RAG）与流式输出**的 FastAPI 服务，配套完整接口用例与持续集成。

```python
# 0. 知识库：rules.txt 一行一条，读不到退回内置常量
KNOWLEDGE = load_knowledge(Path(__file__).parent / "rules.txt")

# 1. 检索：把问题丢进向量库找最相关的片段，超阈值的丢掉
results = get_collection().query(query_texts=[question], n_results=2)

# 2. 流式作答：前端能一段一段地"打字"
response = await client.chat.completions.create(model=..., messages=[...], stream=True)
return StreamingResponse(generate(), media_type="text/plain")
```

- **16 条离线用例 + 9 条真实检索集成用例**，覆盖知识库加载、检索层、阈值过滤、正常流、参数校验、上游异常、跨域
- 向量库与上游调用默认打桩，**没有 API Key、不下载 embedding 模型的 CI 环境也能全绿**
- 真实链路用 `pytest -m live` / `RUN_RAG_INTEGRATION=1` 单独验证，各自一个 CI 作业
- 知识库外置为 `rules.txt`，改资料不用改代码；文件缺失自动退回内置资料
- 配套 `index.html` 打字机页面，双击就能看到流式效果；`test_rag.py` 可单独观察检索命中情况

**关于距离阈值**：机制做了（`RAG_MAX_DISTANCE`，超阈值视为没查到），但实测后默认关闭——
Chroma 默认的英文 embedding 下，库外问题（0.34）反而比合法问题（0.46）距离更近，
不存在能切开的阈值。完整实测数据见 [接口自动化测试/README.md](./接口自动化测试/README.md#距离阈值实测为什么默认关闭)。

用例覆盖矩阵与设计取舍见 [接口自动化测试/README.md](./接口自动化测试/README.md)。

## 核心模块二：AI 应用与评测

这一块回答面试里最常被追问的问题：大模型输出每次都不一样，`assert a == b` 直接失效，怎么测？

答案是**按确定性分层**，越靠近模型的越难测：

| 层 | 测什么 | 怎么测 | 文件 |
| --- | --- | --- | --- |
| 工具层 | Agent 要调的本地函数 | 参数化断言：空值、超长、路径穿越、非法后缀 | `tool_mcp_demo.py`、`test_ai_eval.py` |
| 输出契约层 | 评审结论「通过/打回」 | 正则容忍 markdown 星号与中英文冒号 | `test_ai_eval.py` |
| 输入防护层 | Prompt 注入 | 关键词黑名单，命中即拦截 | `test_ai_eval.py` |
| 回答质量层 | 相关性、幻觉、拒答 | LLM-as-a-Judge 结构化 JSON 打分 | `eval_ai_system.py` |

- `test_ai_eval.py` 共 **14 条用例**，纯离线、不需要 Key，是 CI 的第二个作业
- 三个需要 Key 的脚本全部改成 `os.getenv("DEEPSEEK_API_KEY")`，仓库里只有 `.env.example`
- 脚本主体包进 `main()`：`multi_agent_test.py` 的文件名匹配 pytest 的 `*_test.py` 规则，
  不加保护的话任何人跑一次 `pytest` 都会发起真实 API 调用

详见 [AI应用与评测/README.md](./AI应用与评测/README.md)。

## 快速开始

```bash
git clone https://github.com/Zedalex99/software-testing-notes.git
cd software-testing-notes
```

**接口自动化用例（不需要 Key）：**

```bash
cd 接口自动化测试
pip install -r requirements.txt
pytest                    # 全量离线：15 passed / 10 skipped
```

**真实向量检索集成用例（不需要 Key，要下 80MB 模型）：**

```bash
cd 接口自动化测试
RUN_RAG_INTEGRATION=1 pytest -v tests/test_rag_integration.py
# Windows PowerShell: $env:RUN_RAG_INTEGRATION="1"; pytest -v tests/test_rag_integration.py
```

**AI 评测用例（不需要 Key）：**

```bash
cd AI应用与评测
pytest -v test_ai_eval.py
```

**启动服务看流式效果 / 跑需要 Key 的脚本：**

```bash
copy .env.example .env    # 填入 DEEPSEEK_API_KEY
python 接口自动化测试/server.py    # 然后打开 index.html
```

## 仓库结构

```
software-testing-notes/
├── .github/workflows/
│   ├── api-test.yml              # CI：push 即跑离线用例并归档 Allure 结果
│   ├── rag-integration.yml       # CI：push 即跑真实向量检索集成用例
│   └── ai-eval.yml               # CI：push 即跑 AI 评测用例（Ubuntu + Python 3.11）
├── 接口自动化测试/                 # 核心模块一：FastAPI RAG 服务 + pytest + CI
│   ├── server.py                 # /health、/chat（rules.txt + 向量检索 + 防幻觉 + 流式）
│   ├── rules.txt                 # 知识库原文，一行一条，缺文件自动退回内置常量
│   ├── index.html                # 打字机前端，验证流式效果
│   ├── test_rag.py               # 向量库最小 demo：灌数据 + 检索
│   ├── conftest.py               # pytest 夹具（向量库与上游打桩）
│   ├── tests/test_chat_api.py    # 16 条离线接口用例
│   ├── tests/test_rag_integration.py  # 9 条真实检索集成用例（默认跳过）
│   ├── requirements.txt
│   └── .env.example
├── AI应用与评测/                   # 核心模块二：AI 系统怎么测
│   ├── test_ai_eval.py           # 14 条离线用例：工具安全 / 输出契约 / 注入检测
│   ├── multi_agent_test.py       # 三 Agent 协作，评审打回重写
│   ├── tool_mcp_demo.py          # Agent 调工具 + 工具边界测试
│   ├── eval_ai_system.py         # LLM 裁判四维打分，输出评测报告
│   └── README.md
├── Fiddler抓包实战/                # 抓包与协议
├── Apifox测试/
│   └── 接口测试工具.apifox.json   # 可直接导入 Apifox 的用例配置
├── 调用API开发智能助手/
│   └── chat_ai.py                # LLM 命令行脚本，messages 维护多轮上下文
├── FastAPI接口测试/
└── Ai工具提效/                    # Coze 用例生成助手
```

## 安全约定

- 源码里不写真实密钥，一律 `os.getenv("DEEPSEEK_API_KEY")`
- `.env` 已在 `.gitignore` 中忽略，仓库只提交 `.env.example`
- 运行产物（`cases.txt`、`test_ok.txt`、评测报告）不入库

## 技术栈

Python · pytest · FastAPI · Pydantic · ChromaDB · OpenAI SDK · Apifox · Fiddler · Allure · GitHub Actions · DeepSeek API · Coze

---

求职方向：软件测试 / 测试开发（实习生）。欢迎通过 Issue 或 GitHub 主页联系。