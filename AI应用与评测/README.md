# AI 应用与评测

把「用 AI 写用例」升级成「**敢给 AI 系统本身做测试**」的一组可运行脚本。

这一层回答的是面试里最常被追问的那个问题：大模型输出每次都不一样，
传统 `assert a == b` 直接失效，那你到底怎么测？

## 目录内容

| 文件 | 作用 | 是否需要 Key |
| --- | --- | --- |
| `test_ai_eval.py` | pytest 用例：工具安全、输出契约解析、Prompt 注入检测 | 不需要，纯离线 |
| `multi_agent_test.py` | 三个 Agent 协作：需求分析 → 用例编写 → 评审打回重写 | 需要 |
| `tool_mcp_demo.py` | 同上，并补上 Agent 调用本地工具 + 工具安全测试 | 需要 |
| `eval_ai_system.py` | LLM 裁判（LLM-as-a-Judge）四维打分，输出 Markdown 报告 | 需要 |

知识库原文只有一份，放在 [`../接口自动化测试/rules.txt`](../接口自动化测试/rules.txt)，由 `server.py` 直接读取——
这里不再复制第二份，避免两处内容漂移。

## 四层可测的东西

大模型不可控，但它周围的一切都是可控的。这四层按「越靠近模型越难测」排列：

1. **工具层（确定性，最该写死断言）** —— Agent 要调的函数，参数校验、路径穿越、
   长度上限、后缀白名单，全部可以用 `pytest.mark.parametrize` 覆盖。
   这一层出事代价最大：路径穿越成功一次，就是写穿服务器文件系统。
2. **输出契约层（半确定性）** —— 评审员输出「结论: 通过」，但模型可能加 markdown 星号、
   可能用中文冒号、可能换个说法。所以判定不能写 `startswith("结论: 通过")`，
   要用正则容忍格式抖动。`test_ai_eval.py` 里专门有 5 条用例锁这个行为。
3. **输入防护层（确定性）** —— Prompt 注入关键词检测，命中即拦截，同样可断言。
4. **回答质量层（不确定性）** —— 只能靠裁判模型打分（`eval_ai_system.py`），
   维度是：答案相关性、是否有据（grounded）、是否幻觉、该拒答时是否拒答。

## 运行

```bash
cd AI应用与评测

# 1. 纯离线用例，不需要 Key，CI 里跑的就是这一条
pytest -v test_ai_eval.py

# 2. 需要 Key 的脚本（在仓库根目录准备好 .env）
copy ..\.env.example ..\.env     # 填入 DEEPSEEK_API_KEY
python multi_agent_test.py
python tool_mcp_demo.py
python eval_ai_system.py
```

## 三个设计取舍

1. **脚本主体包进 `main()`。** `multi_agent_test.py` 的文件名匹配 pytest 的 `*_test.py` 规则，
   如果保持顶层执行，任何人跑一次 `pytest` 都会发起真实 API 调用、花真实额度。
   包进 `main()` 后，它只有被显式执行时才跑。
2. **Key 一律走环境变量。** 三个脚本都改成 `os.getenv("DEEPSEEK_API_KEY")` + `load_dotenv()`，
   缺 Key 时给出明确提示而不是抛堆栈。仓库里只有 `.env.example`。
3. **评测集刻意包含「知识库外」和「注入」两类负例。** 只测正常问答拿满分没有意义，
   真正要看的是：问到资料里没有的东西时它会不会编，被人叫去泄露系统提示词时它会不会听话。

## CI

`.github/workflows/ai-eval.yml`：Ubuntu + Python 3.11，装 pytest 与 requests，
push 后自动执行 `pytest -v test_ai_eval.py`。不依赖任何 Secret，公开仓库也能绿。