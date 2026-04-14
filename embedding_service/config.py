"""
配置管理模块
"""
import os
from pathlib import Path

# 项目根目录
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
VECTOR_STORE_DIR = BASE_DIR / "vector_store"

# 模型路径 - 使用环境变量或默认值
import os
MODELS_BASE_PATH = os.environ.get("MODELS_BASE_PATH", "/models")

BGE_M3_MODEL_PATH = f"{MODELS_BASE_PATH}/bge-m3"
BGE_RERANKER_MODEL_PATH = f"{MODELS_BASE_PATH}/bge-reranker-v2-m3"
BERT_CHINESE_MODEL_PATH = f"{MODELS_BASE_PATH}/bert-base-chinese"

# DeepSeek API配置
DEEPSEEK_API_KEY = "sk-ca3a416198f140d2842750976c6a5e75"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"

# ChromaDB配置
CHROMA_COLLECTION_NAME = "audit_documents"
CHROMA_PERSIST_DIRECTORY = str(VECTOR_STORE_DIR / "chroma_db")

# 服务配置
API_HOST = "0.0.0.0"
API_PORT = 8000

# RAG流程配置
INITIAL_TOP_K = 50      # 粗排截取数量
FINAL_TOP_K = 5         # 精排截取数量
RRF_K_VALUE = 60        # RRF融合参数

# 文本分割配置
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

# 日志配置
LOG_LEVEL = "DEBUG"
