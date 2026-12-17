"""
Multi-Agent 协作：需求分析员 → 用例编写员 → 评审员，Supervisor 最多调度 3 轮。

每个 Agent 就是一套独立 system prompt（上下文隔离），三条链路串起来形成
「生成 → 评审 → 打回重写」的闭环，用来验证多角色协作能否稳定产出可用用例。

运行（先在本目录或仓库根目录放好 .env，填入 DEEPSEEK_API_KEY）：
    copy .env.example .env
    python multi_agent_test.py

说明：脚本主体放在 main() 里，避免被 pytest 的 *_test.py 规则连带收集、
在 CI 里意外发起真实 API 调用。
"""

import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = None


def get_client() -> OpenAI:
    """惰性初始化，缺少 Key 时给出明确提示，而不是抛一堆堆栈。"""
    global client
    if client is None:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise SystemExit("未配置 DEEPSEEK_API_KEY：请复制 .env.example 为 .env 并填入 Key")
        client = OpenAI(
            api_key=api_key,
            base_url=os.getenv("LLM_BASE_URL", "https://api.deepseek.com"),
        )
    return client


# 1. 通用调用函数：每个 Agent 其实就是一套不同的 system prompt
def call_agent(role_name, system_prompt, user_prompt):
    response = get_client().chat.completions.create(
        model=os.getenv("LLM_MODEL", "deepseek-chat"),
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
        max_tokens=900,
    )
    return response.choices[0].message.content.strip()


# 2. 三个角色的提示词（上下文隔离）
analyst_prompt = """你是资深软件测试需求分析员。
请把用户需求拆成测试点，只输出简洁列表：
1. 正常场景
2. 异常场景
3. 边界值
4. 等价类（有效/无效）
不要写代码，不要寒暄。"""

writer_prompt = """你是软件测试用例编写员。
根据测试点编写标准测试用例，每条包含：
用例编号、标题、前置条件、操作步骤、预期结果、优先级。
只输出表格文本，不要寒暄。"""

reviewer_prompt = """你是严格的测试评审员。
检查用例是否覆盖：正常、异常、边界值、等价类。
第一行必须输出：结论: 通过 或 结论: 打回
第二行开始列出问题或缺失点。
不要寒暄。"""

# 3. 原始需求
requirement = """
用户登录功能：
账号为11位手机号；密码6-16位且必须包含字母和数字；
连续输错5次锁定15分钟。
"""


def main():
    # 4. Supervisor 调度循环：最多3轮，防死循环
    max_rounds = 3
    test_points = ""
    cases = ""
    review = ""
    passed = False

    for round_no in range(1, max_rounds + 1):
        print(f"\n========== 第 {round_no} 轮 ==========")

        # 4.1 需求分析（只跑一次即可）
        if not test_points:
            test_points = call_agent(
                "需求分析员", analyst_prompt,
                f"需求：{requirement}"
            )
            print("\n【需求分析员输出测试点】\n", test_points)

        # 4.2 编写用例（如果评审打回，就带上评审意见重写）
        writer_input = f"需求：{requirement}\n\n测试点：\n{test_points}"
        if review and ("打回" in review):
            writer_input += f"\n\n上一轮评审打回意见，请针对性修复：\n{review}"

        cases = call_agent("用例编写员", writer_prompt, writer_input)
        print("\n【用例编写员输出用例】\n", cases)

        # 4.3 评审
        review = call_agent(
            "评审员", reviewer_prompt,
            f"需求：{requirement}\n\n待评审用例：\n{cases}"
        )
        print("\n【评审员输出】\n", review)

        # 4.4 判断是否通过（简单字符串判断）
        if review.startswith("结论: 通过") or review.startswith("结论：通过"):
            passed = True
            print("\n>>> 评审通过，流程结束。")
            break
        else:
            print("\n>>> 评审打回，准备重写。")

    if not passed:
        print(f"\n>>> 已达到最大轮数 {max_rounds}，强制结束并输出兜底结果。")

    print("\n========== 最终结果 ==========")
    print("是否通过：", passed)
    print("\n最终测试点：\n", test_points)
    print("\n最终用例：\n", cases)
    print("\n最终评审：\n", review)


if __name__ == "__main__":
    main()