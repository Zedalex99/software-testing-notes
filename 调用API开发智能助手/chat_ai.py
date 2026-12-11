from openai import OpenAI

client = OpenAI(
    api_key="sk-e0a7acfe0eb441c9b0ed80339e23e1f9", 
    base_url="https://api.deepseek.com"
)

print("=== AI 助手已启动 (输入 'quit' 退出) ===")

# 用一个列表来保存聊天记录（这就是 AI 的“记忆”）
messages = [
    {"role": "system", "content": "你是一个专业的软件测试工程师助理，说话简洁硬核。"}
]

while True:
    user_input = input("\n你: ")
    if user_input.lower() == 'quit':
        break
    
    # 把你的话加入记录
    messages.append({"role": "user", "content": user_input})
    
    # 发送整个记录给 AI
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages
    )
    
    # 获取 AI 回复
    ai_reply = response.choices[0].message.content
    
    # 把 AI 的回复也加入记录，让它记住自己说过什么
    messages.append({"role": "assistant", "content": ai_reply})
    
    print(f"AI: {ai_reply}")