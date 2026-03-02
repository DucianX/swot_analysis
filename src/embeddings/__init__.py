# embeddings 包：文本向量化（OpenAI Embeddings）
# 做什么：将文本转为向量，供 OpenSearch 存储与语义检索
# 对外：get_embedding_model

from src.embeddings.embedding_service import get_embedding_model

__all__ = ["get_embedding_model"]
