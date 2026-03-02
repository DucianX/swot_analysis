# ingestion 包：文档摄取与分块
# 做什么：把行业报告（PDF/文本等）加载并切成适合向量检索的块
# 对外主要接口：load_and_split_documents

from src.ingestion.document_loader import load_and_split_documents

__all__ = ["load_and_split_documents"]
