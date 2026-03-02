# vector_store 包：AWS OpenSearch 向量存储与检索
# 做什么：将文档向量写入 OpenSearch，并支持按语义相似度检索
# 对外：get_vector_store、search_similar、add_documents

from src.vector_store.opensearch_store import (
    get_vector_store,
    search_similar,
    add_documents,
)

__all__ = ["get_vector_store", "search_similar", "add_documents"]
