import chromadb

# 1. 启动 ChromaDB 本地服务（相当于在你自己电脑上开了个微型数据库）
# 这个操作不会联网，纯本地跑
chroma_client = chromadb.Client()

# 2. 创建一个集合（Collection）
# 你可以把 Collection 理解为 MySQL 里的“一张表”
collection = chroma_client.create_collection(name="company_rules")

# 3. 准备测试数据（假装这是你从 PDF 里读出来的公司制度）
documents = [
    "出差去北京、上海、广州、深圳等一线城市，住宿标准为每天 600 元。",
    "出差去二线及以下城市，住宿标准为每天 400 元。",
    "乘坐高铁出差必须购买二等座，飞机购买经济舱。",
    "公司食堂周一中午提供红烧肉，周五下午茶是奶茶。"
]

# 4. 把数据存入数据库
# 这步底层会调用一个非常小的模型，把文字转换成数字向量
collection.add(
    documents=documents,
    ids=["id1", "id2", "id3", "id4"]
)

print("【系统提示】数据已成功存入向量数据库！\n")

# 5. 模拟用户提问
# 注意：这个问题里没有出现“差旅费”或“一线城市”的原词，但意思是对应的
query_text = "我明天要去上海出差，晚上住宿能报销多少？"
print(f"用户提问: {query_text}\n")

# 6. 去数据库里检索最相关的 2 条记录
results = collection.query(
    query_texts=[query_text],
    n_results=2
)

# 7. 打印检索结果
print("【数据库检索结果】最相关的片段如下：")
for doc in results['documents'][0]:
    print(f"- {doc}")