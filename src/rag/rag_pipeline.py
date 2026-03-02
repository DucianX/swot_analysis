"""
RAG 管道 — rag_pipeline.py

做什么：
  实现「检索 + 生成」的 RAG 流程：用户输入问题 → 从 OpenSearch 检索相关文档块 →
  将问题与文档块一起拼成 prompt → 调用 LLM 生成回答。
  对应简历中的「Built RAG pipeline processing 50+ industry reports and competitor documents」。

怎么做：
  1. 使用 vector_store.search_similar(query, top_k) 得到相关 Document 列表及分数。
  2. 将 Document 的 page_content 与 source 等格式化为「上下文」字符串。
  3. 使用 LangChain 的 LLM（OpenAI）+ PromptTemplate 生成回答；可选返回引用来源供证据追溯。

为什么：
  RAG 用「检索到的真实文档」约束 LLM 输出，减少幻觉，并支持「证据追溯」与「置信度」设计。
"""

from typing import List, Optional

from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import Document, HumanMessage, SystemMessage

from src.vector_store.opensearch_store import search_similar

try:
    from config.settings import settings
except ImportError:
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from config.settings import settings


def _format_docs(docs_with_score: List[tuple]) -> str:
    """将 (Document, score) 列表格式化为给 LLM 的上下文字符串，并保留来源。"""
    parts = []
    for i, (doc, score) in enumerate(docs_with_score, 1):
        source = doc.metadata.get("source", "unknown")
        parts.append(f"[{i}] (来源: {source}, 相关度: {score:.3f})\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


def _get_llm() -> ChatOpenAI:
    """获取 OpenAI LLM 实例。"""
    return ChatOpenAI(
        model=settings.openai_llm_model,
        openai_api_key=settings.openai_api_key,
        temperature=0.3,
    )


def query_rag(
    query: str,
    top_k: int = 10,
    return_sources: bool = True,
) -> tuple[str, List[tuple[Document, float]]]:
    """
    RAG 查询主入口。

    步骤：
      1. 用 query 在 OpenSearch 中做 similarity_search_with_score，取 top_k 条。
      2. 将检索结果格式化为 context 字符串。
      3. 用 System + User prompt 调用 LLM，要求基于 context 回答。

    返回：
      (answer_text, docs_with_scores)：回答内容与检索到的文档列表（用于证据追溯）。
    """
    docs_with_score = search_similar(query, k=top_k)
    if not docs_with_score:
        return "未检索到相关文档，请先入库或调整查询。", []

    context = _format_docs(docs_with_score)
    llm = _get_llm()

    system = (
        "你是一个市场分析专家。请仅根据下面提供的「参考文档」内容回答问题。"
        "若文档中无相关信息，请明确说明「文档中未提及」。不要编造内容。"
    )
    user = (
        "参考文档：\n\n{context}\n\n"
        "问题：{query}\n\n"
        "请给出简洁、有条理的回答。"
    ).format(context=context, query=query)

    messages = [
        SystemMessage(content=system),
        HumanMessage(content=user),
    ]
    response = llm.invoke(messages)
    answer = response.content if hasattr(response, "content") else str(response)

    if return_sources:
        return answer, docs_with_score
    return answer, []
