"""
批量入库脚本 — ingest_documents.py

做什么：
  从命令行指定路径（默认 sample_docs）加载文档并写入 OpenSearch，
  便于在启动 API 前预先构建向量索引，对应「处理 50+ 行业报告」的流程。

怎么做：
  1. 将项目根加入 sys.path，保证能 import config 和 src。
  2. 调用 load_and_split_documents(path) 得到分块列表。
  3. 调用 add_documents(chunks) 写入 OpenSearch。

为什么：
  首次使用或新增报告后，需要先入库再使用检索与 SWOT；脚本化便于 CI 或定时任务。
"""

import sys
from pathlib import Path

# 保证从项目根运行时可找到 config 和 src
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ingestion.document_loader import load_and_split_documents
from src.vector_store.opensearch_store import add_documents


def main():
    # 默认使用项目下的 sample_docs 目录；可通过命令行参数覆盖
    default_path = ROOT / "sample_docs"
    path = sys.argv[1] if len(sys.argv) > 1 else str(default_path)

    print(f"正在从路径加载并分块: {path}")
    docs = load_and_split_documents(path)
    if not docs:
        print("未找到可加载的文档，请确认路径下存在 .pdf / .txt / .md 文件。")
        sys.exit(1)

    print(f"共 {len(docs)} 个块，正在写入 OpenSearch ...")
    ids = add_documents(docs)
    if ids is None:
        print("写入 OpenSearch 失败，请检查 .env 中的 OpenSearch 配置与网络。")
        sys.exit(1)
    print(f"入库完成，写入 {len(ids)} 条。")


if __name__ == "__main__":
    main()
