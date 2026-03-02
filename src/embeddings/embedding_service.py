"""
嵌入服务 — embedding_service.py

做什么：
  封装 OpenAI 的 Embedding 模型，对外提供「文本 → 向量」的能力。
  LangChain 的 OpenSearch 与 RAG 链会调用该 embedding 做索引与检索。

怎么做：
  使用 langchain_openai 的 OpenAIEmbeddings，传入配置中的 model 与 api_key。
  通过单例或工厂函数返回同一实例，避免重复创建连接。

为什么：
  简历明确使用「OpenAI embeddings」；统一封装便于切换模型或增加缓存等扩展。
"""

from functools import lru_cache

from langchain_openai import OpenAIEmbeddings

try:
    from config.settings import settings
except ImportError:
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from config.settings import settings


@lru_cache(maxsize=1)
def get_embedding_model() -> OpenAIEmbeddings:
    """
    获取 OpenAI Embeddings 单例。
    使用 lru_cache 保证全局只创建一个实例，节省资源。
    """
    return OpenAIEmbeddings(
        model=settings.openai_embedding_model,
        openai_api_key=settings.openai_api_key,
    )
