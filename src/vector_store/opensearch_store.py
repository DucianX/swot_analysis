"""
OpenSearch 向量存储 — opensearch_store.py

做什么：
  使用 AWS OpenSearch（或兼容 OpenSearch 的服务）存储文档块的向量，
  并支持「给定查询向量 → 返回最相似的 k 条文档」的语义检索。
  对应简历中的「Implemented vector-based semantic search using AWS OpenSearch and OpenAI embeddings」。

怎么做：
  1. 使用 LangChain 的 OpenSearchVectorSearch，需传入 OpenSearch 连接与 Embedding 模型。
  2. 写入：add_documents(docs) 会对每个 doc 调用 embedding 再写入索引。
  3. 检索：similarity_search_with_score(query, k) 返回最相似的 k 条及分数。

为什么：
  OpenSearch 支持 kNN 向量索引，适合大规模文档；与 LangChain 集成后可直接用于 RAG 的检索步骤。
"""

from typing import List, Optional

from langchain.schema import Document
from langchain_community.vectorstores import OpenSearchVectorSearch

from src.embeddings.embedding_service import get_embedding_model

try:
    from config.settings import settings
except ImportError:
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from config.settings import settings


def _use_ssl() -> bool:
    """是否使用 HTTPS（如 AWS OpenSearch 通常为 True）。"""
    return settings.opensearch_host.startswith("https://") or getattr(
        settings, "opensearch_use_ssl", False
    )


def _connection_url() -> str:
    """拼出 OpenSearch 的完整 URL（含 http/https），供 LangChain 使用。"""
    base = settings.opensearch_host.rstrip("/")
    if not base.startswith("http://") and not base.startswith("https://"):
        base = ("https://" if _use_ssl() else "http://") + base
    port = getattr(settings, "opensearch_port", 9200)
    # 若 URL 已包含端口（例如 https://host:9200）则不再追加
    if base.startswith("http://") or base.startswith("https://"):
        after = base.split("//", 1)[-1]
        if "/" not in after and ":" in after:
            return base  # 已有 host:port
        if "/" not in after and ":" not in after:
            return f"{base}:{port}"
    return base


# 全局 VectorStore 实例，首次使用时创建
_vector_store: Optional[OpenSearchVectorSearch] = None


def get_vector_store() -> OpenSearchVectorSearch:
    """
    获取或创建 OpenSearch 向量存储实例。
    若索引不存在，LangChain 会在首次 add_documents 时尝试创建（取决于版本/配置）。
    """
    global _vector_store
    if _vector_store is not None:
        return _vector_store

    embedding = get_embedding_model()
    http_auth = None
    if settings.opensearch_user and settings.opensearch_password:
        http_auth = (settings.opensearch_user, settings.opensearch_password)

    _vector_store = OpenSearchVectorSearch(
        opensearch_url=_connection_url(),
        index_name=settings.opensearch_index_name,
        embedding_function=embedding,
        use_ssl=_use_ssl(),
        verify_certs=_use_ssl(),
        http_auth=http_auth,
        space_type="cosinesimil",
    )
    return _vector_store


def add_documents(documents: List[Document]) -> Optional[List[str]]:
    """
    将分块后的 Document 列表写入 OpenSearch（会先做 embedding 再写入）。
    返回：写入的文档 ID 列表（若后端支持），失败时返回 None。
    """
    if not documents:
        return []
    store = get_vector_store()
    try: 
        ids = store.add_documents(documents)
        return ids
    except Exception as e:
        print(f"OpenSearch add_documents 失败: {e}")
        return None


def search_similar(query: str, k: int = 5) -> List[tuple[Document, float]]:
    """
    语义检索：根据 query 的向量在 OpenSearch 中检索最相似的 k 条文档，
    返回 (Document, score) 列表。score 为相似度（部分实现为距离，需看 LangChain 版本）。
    """
    store = get_vector_store()
    try:
        return store.similarity_search_with_score(query, k=k)
    except Exception as e:
        print(f"OpenSearch similarity_search 失败: {e}")
        return []
