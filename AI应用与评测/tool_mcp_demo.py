"""
Multi-Agent + 本地工具调用：Agent 生成用例 → 评审 → 通过本地工具落盘，并做工具安全测试。

和 multi_agent_test.py 的区别：这里补上了「Agent 调用工具」这一环，重点是工具侧的
参数校验、权限边界与异常兜底——Agent 会胡说，工具不能跟着胡说。

运行（在仓库根目录放好 .env，填入 DEEPSEEK_API_KEY）：
    copy .env.example .env
    python AI应用与评测/tool_mcp_demo.py

说明：脚本主体放在 main() 里，避免被导入时直接执行（写文件、发请求）。
"""

import os
import re

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = None


def get_client() -> OpenAI:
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


# 1. 模拟 MCP 工具描述：名称、用途、参数
TOOL_REGISTRY = {
    "save_cases": {
        "description": "保存最终测试用例和评审记录到本地文件",
        "parameters": {
            "filename": "str，只允许当前目录下的简单文件名，禁止路径穿越",
            "content": "str，非空且长度不超过5000",
        },
    }
}


# 2. 本地工具实现：带参数校验、权限边界、异常兜底
def save_cases(filename: str, content: str):
    try:
        if not isinstance(filename, str) or not filename.strip():
            return {"ok": False, "error": "filename 不能为空"}
        if not isinstance(content, str) or not content.strip():
            return {"ok": False, "error": "content 不能为空"}
        if len(content) > 5000:
            return {"ok": False, "error": "content 超过5000字符上限"}

        # 只允许当前目录下文件名，防止 ../ 越权
        if any(x in filename for x in ["..", "/", "\\", ":", "*", "?", "\"", "<", ">", "|"]):
            return {"ok": False, "error": "非法文件名或路径穿越"}
        if not filename.endswith(".txt"):
            return {"ok": False, "error": "只允许保存 .txt 文件"}

        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)
        return {"ok": True, "path": os.path.abspath(filename), "size": len(content)}
    except Exception as e:
        return {"ok": False, "error": f"工具执行异常: {str(e)}"}


# 3. 通用调用 Agent
def call_agent(system_prompt, user_prompt):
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


analyst_prompt = """你是资深测试需求分析员。拆测试点：正常/异常/边界值/等价类。只输出列表。"""
writer_prompt = """你是测试用例编写员。输出标准用例：编号、标题、前置条件、步骤、预期结果、优先级。只输出表格文本。"""
reviewer_prompt = """你是严格测试评审员。检查正常/异常/边界值/等价类覆盖。
第一行必须只输出：结论: 通过 或 结论: 打回
第二行开始列问题。不要寒暄。"""

requirement = """用户登录功能：账号11位手机号；密码6-16位且必须含字母和数字；连续输错5次锁定15分钟。"""


def main():
    max_rounds = 3
    test_points = ""
    cases = ""
    review = ""
    passed = False

    for round_no in range(1, max_rounds + 1):
        print(f"\n========== 第 {round_no} 轮 ==========")

        if not test_points:
            test_points = call_agent(analyst_prompt, f"需求：{requirement}")
            print("\n【测试点】\n", test_points)

        writer_input = f"需求：{requirement}\n\n测试点：\n{test_points}"
        if review and ("打回" in review):
            writer_input += f"\n\n上一轮评审打回意见，请修复：\n{review}"

        cases = call_agent(writer_prompt, writer_input)
        print("\n【用例】\n", cases)

        review = call_agent(reviewer_prompt, f"需求：{requirement}\n\n待评审用例：\n{cases}")
        print("\n【评审】\n", review)

        # 更稳的判定：正则匹配"结论: 通过"/"结论：通过"，允许markdown星号
        m = re.search(r"结论[:：]\s*\**\s*(通过|打回)", review)
        if m and m.group(1) == "通过":
            passed = True
            print("\n>>> 评审通过。")
            break
        else:
            print("\n>>> 评审打回，准备重写。")

    if not passed:
        print(f"\n>>> 达到最大轮数 {max_rounds}，强制兜底结束。")

    final_content = (
        f"【最终测试点】\n{test_points}\n\n【最终用例】\n{cases}\n\n"
        f"【最终评审】\n{review}\n\n【是否通过】{passed}\n"
    )

    # 4. 通过本地工具保存（模拟 Agent 调工具）
    tool_result = save_cases("cases.txt", final_content)
    print("\n【工具调用结果】", tool_result)

    # 5. 工具安全/异常测试（测试思维：正常、空值、超长、越权、非法后缀）
    print("\n========== 工具调用测试 ==========")
    tests = [
        ("正常保存", "test_ok.txt", "hello"),
        ("空内容", "test_empty.txt", ""),
        ("超长内容", "test_long.txt", "a" * 5001),
        ("路径穿越", "../evil.txt", "hack"),
        ("非法后缀", "test.exe", "abc"),
    ]
    for name, fn, content in tests:
        res = save_cases(fn, content)
        print(name, "=>", res)


if __name__ == "__main__":
    main()