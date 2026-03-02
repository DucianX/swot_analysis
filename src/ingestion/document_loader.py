"""
文档摄取与分块 — document_loader.py

做什么：
  从本地目录或单个文件中加载行业报告（支持 .pdf、.txt 等），
  将每份文档切分成大小适中的「块」（chunk），并保留来源信息（metadata），
  供后续做向量化和写入 OpenSearch。

怎么做：
  1. 使用 LangChain 的 DirectoryLoader / PyPDFLoader / TextLoader 按扩展名加载。
  2. 使用 RecursiveCharacterTextSplitter 按字符数+重叠进行分块，尽量在句/段边界切。
  3. 每个 chunk 带上 source（文件名）等 metadata，便于证据追溯。

为什么：
  大文档不能整篇向量化检索，必须分块；块太小会丢失上下文，块太大会降低检索精度，
  所以用 chunk_size + chunk_overlap 做平衡。保留 source 是为了实现「证据追溯」。
"""

from pathlib import Path
from typing import List

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document

# 从项目根读取 config（若在子目录运行需保证能找到 config）
try:
    from config.settings import settings
except ImportError:
    import sys
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from config.settings import settings


def _get_text_splitter() -> RecursiveCharacterTextSplitter:
    """创建文本分割器，使用配置中的 chunk_size 和 chunk_overlap。"""
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", "。", "；", " ", ""],
    )


def load_documents_from_path(path: str) -> List[Document]:
    """
    从指定路径加载文档。
    - 若是目录：递归加载其中的 .pdf、.txt 文件。
    - 若是文件：按扩展名选择对应 Loader 加载。

    返回 LangChain Document 列表（每个 Document 有 page_content 和 metadata）。
    """
    path_obj = Path(path).resolve()
    if not path_obj.exists():
        return []

    if path_obj.is_file():
        suffix = path_obj.suffix.lower()
        if suffix == ".pdf":
            loader = PyPDFLoader(str(path_obj))
        elif suffix in (".txt", ".md"):
            loader = TextLoader(str(path_obj), encoding="utf-8")
        else:
            return []
        docs = loader.load()
        for d in docs:
            d.metadata["source"] = d.metadata.get("source") or path_obj.name
        return docs

    # 目录：按类型分别加载
    docs = []
    for ext in (".pdf", ".txt", ".md"):
        for f in path_obj.rglob(f"*{ext}"):
            if not f.is_file():
                continue
            try:
                if ext == ".pdf":
                    loader = PyPDFLoader(str(f))
                else:
                    loader = TextLoader(str(f), encoding="utf-8")
                loaded = loader.load()
                for d in loaded:
                    d.metadata["source"] = d.metadata.get("source") or str(f.name)
                docs.extend(loaded)
            except Exception as e:
                print(f"加载失败 {f}: {e}")
    return docs


def load_and_split_documents(path: str) -> List[Document]:
    """
    主入口：加载 path 下的文档并分块。

    步骤：
      1. load_documents_from_path(path) 得到原始 Document 列表。
      2. 用 RecursiveCharacterTextSplitter 对每个 Document 的 page_content 分块。
      3. 每个新块保留原 metadata（如 source），便于后续证据追溯。

    返回：分块后的 Document 列表，可直接交给 embedding + vector_store 写入 OpenSearch。
    """
    raw_docs = load_documents_from_path(path)
    if not raw_docs:
        return []

    splitter = _get_text_splitter()
    chunks: List[Document] = []
    for doc in raw_docs:
        meta = doc.metadata.copy()
        for chunk in splitter.split_text(doc.page_content):
            chunks.append(
                Document(page_content=chunk.strip(), metadata=meta)
            )
    return chunks
