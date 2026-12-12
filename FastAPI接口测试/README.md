# 大模型 API 智能助手与后端接口开发

本项目从零开始探索大语言模型（LLM）的应用落地，实现了从“单机脚本调用”到“Web 后端 API 服务”的完整闭环。

## 技术栈
- **开发语言**：Python
- **大模型底座**：DeepSeek API (兼容 OpenAI SDK)
- **后端框架**：FastAPI、Uvicorn
- **数据校验**：Pydantic

## 实现功能与实操过程

### 1. 基础对话与上下文记忆 (Chat Script)
- 编写 Python 脚本，通过 `openai` 库成功调用 DeepSeek API。
- 利用列表（List）维护 `messages` 历史记录，实现了 AI 的多轮对话上下文记忆功能。

### 2. Web 后端接口封装 (FastAPI)
- 将单机脚本重构为 Web 服务，使用 FastAPI 框架封装了 `/chat` 接口。
- 使用 Pydantic 定义了严格的数据请求模型（`ChatRequest`），确保输入的合法性。
- 使用 Uvicorn 启动本地服务器。

### 3. 接口联调与测试验证
- 成功启动 Uvicorn 服务器，访问自动生成的 Swagger UI 接口文档。
- 通过浏览器发送 POST 请求（JSON 格式），成功接收到大模型返回的结构化 JSON 响应。
- **验证结果**：HTTP 状态码返回 `200 OK`，`status` 为 `success`。

<img width="1682" height="1058" alt="image" src="https://github.com/user-attachments/assets/2dcb42b5-2de8-4e1e-a6a4-5189e46890cd" />

<img width="1822" height="1038" alt="image" src="https://github.com/user-attachments/assets/74f58387-1da7-4e72-8882-0e7464dcc885" />
