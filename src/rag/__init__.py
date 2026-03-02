# rag 包：RAG（检索增强生成）管道
# 做什么：先根据问题检索相关文档块，再结合问题与文档调用 LLM 生成答案
# 对外：query_rag

from src.rag.rag_pipeline import query_rag

__all__ = ["query_rag"]
