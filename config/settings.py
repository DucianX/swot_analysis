"""
配置模块 — settings.py

做什么：
  从环境变量和默认值中读取所有配置（OpenAI、OpenSearch、索引名、模型名等），
  供 ingestion、vector_store、rag、api 等模块使用。

怎么做：
  使用 pydantic-settings 的 BaseSettings，自动从 .env 和系统环境变量加载，
  并做类型校验与默认值。

为什么：
  集中配置便于切换开发/生产环境，且不把密钥写死在代码里，符合安全与可维护性。
"""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用级配置，字段名与 .env 中的大写变量对应。"""

    # --- OpenAI ---
    openai_api_key: str = Field(default="", env="OPENAI_API_KEY")
    openai_llm_model: str = Field(
        default="gpt-4o-mini",
        env="OPENAI_LLM_MODEL",
        description="用于 RAG 生成的 LLM 模型",
    )
    openai_embedding_model: str = Field(
        default="text-embedding-3-small",
        env="OPENAI_EMBEDDING_MODEL",
        description="用于向量化的 Embedding 模型",
    )

    # --- OpenSearch ---
    opensearch_host: str = Field(default="http://localhost:9200", env="OPENSEARCH_HOST")
    opensearch_port: int = Field(default=9200, env="OPENSEARCH_PORT")
    opensearch_user: str = Field(default="admin", env="OPENSEARCH_USER")
    opensearch_password: str = Field(default="", env="OPENSEARCH_PASSWORD")
    opensearch_index_name: str = Field(
        default="swot_market_docs",
        env="OPENSEARCH_INDEX_NAME",
    )
    # 是否使用 SSL（例如 AWS OpenSearch 使用 443 时）
    opensearch_use_ssl: bool = Field(default=False, env="OPENSEARCH_USE_SSL")

    # --- 文档与分块（可调）---
    chunk_size: int = Field(
        default=1000,
        env="CHUNK_SIZE",
        description="每个文本块的大致字符数",
    )
    chunk_overlap: int = Field(
        default=200,
        env="CHUNK_OVERLAP",
        description="块与块之间的重叠字符数，避免语义被切断",
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# 单例：整个应用只加载一次配置
settings = Settings()
