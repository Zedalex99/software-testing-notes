# software-testing-notes

[![api-test](https://github.com/Zedalex99/software-testing-notes/actions/workflows/api-test.yml/badge.svg)](https://github.com/Zedalex99/software-testing-notes/actions/workflows/api-test.yml)

软件测试求职作品集。按「**抓包发现问题 → 工具验证 → 代码自动化 → 自己造服务练手 → AI 提效**」
的顺序组织，每个目录都是可复现的实操记录，不是纯理论笔记。

## 项目导航

| 目录 | 内容 | 关键点 |
| --- | --- | --- |
| [接口自动化测试](./接口自动化测试) | RAG 智能助手（ChromaDB 检索 + 流式输出）+ pytest 用例 + CI | **核心模块**，16 条用例，15 通过 1 跳过，GitHub Actions 每次提交自动跑 |
| [Fiddler抓包实战](./Fiddler抓包实战) | 移动端抓包、证书安装、断点篡改 | 代理配置、HTTPS 解密、请求参数断点修改 |
| [Apifox测试](./Apifox测试) | 天气查询接口测试配置 | JSONPath 断言、环境变量参数化、多城市数据切换 |
| [调用API开发智能助手](./调用API开发智能助手) | LLM 调用的命令行脚本 | `messages` 列表维护多轮上下文记忆 |
| [FastAPI接口测试](./FastAPI接口测试) | 从脚本到 Web 服务的改造记录 | Pydantic 校验、Swagger 联调 |
| [Ai工具提效](./Ai工具提效) | Coze Agent 辅助生成测试用例 | 结构化 Prompt、等价类与边界值约束 |

## 能力主线

**1. 抓包排查能力** —— 用 Fiddler 把手机流量代理到 PC，装好根证书解密 HTTPS，
在断点里改请求参数观察服务端响应，定位问题出在前端还是接口。

**2. 接口测试设计能力** —— 用 Apifox 构造请求、配 JSONPath 断言、用环境变量做数据切换，
把一条手工调试固化成可重复执行的用例。

**3. 代码自动化能力** —— 同样的场景用 pytest 重写成可入 CI 的用例：
夹具管理、参数化、上游打桩、Allure 报告、GitHub Actions 流水线。

**4. 服务端理解能力** —— 不只测别人写的接口，自己也用 FastAPI + ChromaDB 搭一个 RAG 服务：
向量检索、防幻觉 Prompt、流式输出、CORS、超时与限流兜底。知道接口怎么实现，才知道该测哪里。

**5. AI 提效能力** —— 用 Coze 搭「测试用例生成助手」，把等价类、边界值这些方法
写成约束塞进 Prompt，让 AI 产出的用例是能直接用的表格，而不是一堆废话。

## 核心模块：接口自动化测试

一个带**向量检索（RAG）与流式输出**的 FastAPI 服务，配套完整接口测试用例与持续集成。

```python
# 1. 检索：把问题丢进向量库找最相关的片段
results = get_collection().query(query_texts=[question], n_results=2)

# 2. 流式作答：前端能一段一段地"打字"
response = await client.chat.completions.create(model=..., messages=[{"role": "user", "content": prompt}], stream=True)
return StreamingResponse(generate(), media_type="text/plain")
```

- **16 条用例**，覆盖检索层、正常流、参数校验、上游异常、跨域五个层面
- 向量库与上游调用默认打桩，**没有 API Key、不下载 embedding 模型的 CI 环境也能全绿**
- 真实链路用 `pytest -m live` 单独验证
- 配套 `index.html` 打字机页面，双击就能看到流式效果；`test_rag.py` 可单独观察检索命中情况

用例覆盖矩阵与设计取舍见 [接口自动化测试/README.md](./接口自动化测试/README.md)。

## 快速开始

```bash
git clone https://github.com/Zedalex99/software-testing-notes.git
cd software-testing-notes/接口自动化测试
pip install -r requirements.txt

pytest                    # 跑全量用例，无需 API Key
```

想启动服务看流式效果：

```bash
copy .env.example .env    # 填入 DEEPSEEK_API_KEY
python server.py          # 然后打开 index.html
```

## 目录结构

```
software-testing-notes/
├── .github/workflows/
│   └── api-test.yml              # CI：push 即跑 pytest 并归档 Allure 结果
├── 接口自动化测试/
│   ├── server.py                 # FastAPI 服务：/health、/chat（RAG 检索 + 流式）
│   ├── index.html                # 打字机前端，验证流式效果
│   ├── test_rag.py               # 向量库最小 demo：灌数据 + 检索
│   ├── conftest.py               # pytest 夹具（向量库与上游打桩）
│   ├── tests/test_chat_api.py    # 16 条接口用例
│   ├── requirements.txt
│   └── .env.example
├── Fiddler抓包实战/
├── Apifox测试/
│   └── 接口测试工具.apifox.json   # 可直接导入 Apifox 的用例配置
├── 调用API开发智能助手/
│   └── chat_ai.py
├── FastAPI接口测试/
└── Ai工具提效/
```

## 技术栈

Python · pytest · FastAPI · Pydantic · ChromaDB · Apifox · Fiddler · Allure · GitHub Actions · DeepSeek API · Coze

---

求职方向：软件测试 / 测试开发（实习生）。欢迎通过 Issue 或 GitHub 主页联系。