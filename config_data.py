
import os

md5_path = "./md5.text"

# DashScope API Key
# 优先从环境变量读取，如果没有则使用默认值（建议通过环境变量设置）
dashscope_api_key = os.getenv("DASHSCOPE_API_KEY", "sk-9563e2f4f01d4ba4b1ed9ac002087ab9")


# Chroma
collection_name = "rag"
persist_directory = "./chroma_db"


# spliter
chunk_size = 1000
chunk_overlap = 100
separators = ["\n\n", "\n", ".", "!", "?", "。", "！", "？", " ", ""]
max_split_char_number = 1000        # 文本分割的阈值

#
similarity_threshold = 1            # 检索返回匹配的文档数量

embedding_model_name = "text-embedding-v4"
chat_model_name = "qwen3-max"

session_config = {
        "configurable": {
            "session_id": "user_001",
        }
    }
