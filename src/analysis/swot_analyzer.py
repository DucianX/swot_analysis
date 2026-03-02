"""
SWOT 分析器 — swot_analyzer.py

做什么：
  在 RAG 能力之上，针对「市场/行业」主题生成结构化 SWOT 分析，
  并为每一项（优势/劣势/机会/威胁）提供置信度评分与证据追溯。
  对应简历中的「generate SWOT analysis, enabling confidence scoring and evidence tracing」。

怎么做：
  1. 调用 RAG：以「某行业/市场的 SWOT 分析」为 query 检索相关文档。
  2. 用 LLM 根据检索到的文档，按固定格式输出 S/W/O/T 及每条目的置信度（0~1）。
  3. 将 RAG 返回的文档与 LLM 输出做匹配：为每条 SWOT 项关联最相关的证据片段（如按关键词或交给 LLM 标注）。
  4. 解析为 SWOTResult（含 SWOTItem + EvidenceItem），返回给 API。

为什么：
  置信度让用户判断结论可靠程度；证据追溯满足合规与人工复核需求，体现「自动化市场分析工作流」的价值。
"""

import json
import re
from typing import List, Optional

from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

from src.rag.rag_pipeline import query_rag
from src.models.schemas import (
    SWOTResult,
    SWOTItem,
    EvidenceItem,
)
from langchain.schema import Document

try:
    from config.settings import settings
except ImportError:
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from config.settings import settings


def _get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.openai_llm_model,
        openai_api_key=settings.openai_api_key,
        temperature=0.2,
    )


def _swot_prompt(context: str, query: str) -> str:
    """构造让 LLM 输出结构化 SWOT 的 prompt。"""
    return (
        "你是一位严谨的市场分析专家。请只依据下面给定的参考文档，"
        "对「{query}」进行 SWOT 分析。\n\n"
        "硬性约束：\n"
        "1) 不得编造事实；文档没有明确出现的信息不要写。\n"
        "2) 涉及数字（如份额、合作伙伴数量、增长率）必须可在文档中找到证据；找不到就不要写数字。\n"
        "3) 每条 SWOT 都必须给出 evidence_doc_ids（引用文档编号）和 evidence_quotes（对应原文短句）。\n"
        "4) evidence_quotes 必须是文档中可检索到的原文片段，不要改写。\n"
        "5) 如果没有足够证据，不要硬凑 2~5 条；可以少写。\n\n"
        "参考文档：\n{context}\n\n"
        "请严格按以下 JSON 输出，不要输出其他内容：\n"
        "{{\n"
        '  "strengths": [{{"text":"描述","confidence":0.0,"evidence_doc_ids":[1],"evidence_quotes":["原文短句"]}}],\n'
        '  "weaknesses": [{{"text":"描述","confidence":0.0,"evidence_doc_ids":[2],"evidence_quotes":["原文短句"]}}],\n'
        '  "opportunities": [{{"text":"描述","confidence":0.0,"evidence_doc_ids":[1,3],"evidence_quotes":["原文短句1","原文短句2"]}}],\n'
        '  "threats": [{{"text":"描述","confidence":0.0,"evidence_doc_ids":[4],"evidence_quotes":["原文短句"]}}]\n'
        "}}\n"
        "confidence 范围 0~1；证据越直接、越一致，confidence 越高。"
    ).format(query=query, context=context)


def _parse_swot_json(raw: str) -> Optional[dict]:
    """从 LLM 输出中提取 JSON（可能被 markdown 代码块包裹）。"""
    raw = raw.strip()
    # 去掉可能的 ```json ... ```
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
    if m:
        raw = m.group(1).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def _attach_evidences(
    items: List[dict],
    docs_with_score: List[tuple],
    max_evidences_per_item: int = 2,
) -> List[SWOTItem]:
    """
    为每条 SWOT 项关联证据：用检索到的文档作为证据池，
    简单按顺序或按关键词匹配分配（这里采用「每条取前几条文档摘要」作为通用证据）。
    更精细的做法可让 LLM 为每项标注引用的文档编号。
    """
    result = []
    for item in items:
        text = item.get("text", "")
        conf = item.get("confidence", 0.5)
        if isinstance(conf, str):
            try:
                conf = float(conf)
            except ValueError:
                conf = 0.5
        conf = max(0.0, min(1.0, float(conf)))

        # 根据 LLM 返回的 evidence_doc_ids 精确挂载证据，避免所有条目复用相同证据。
        raw_ids = item.get("evidence_doc_ids", [])
        doc_ids: List[int] = []
        if isinstance(raw_ids, list):
            for rid in raw_ids:
                if isinstance(rid, int) and 1 <= rid <= len(docs_with_score) and rid not in doc_ids:
                    doc_ids.append(rid)

        evidences: List[EvidenceItem] = []
        for doc_id in doc_ids[:max_evidences_per_item]:
            doc, score = docs_with_score[doc_id - 1]
            evidences.append(
                EvidenceItem(
                    content=doc.page_content[:500] + ("..." if len(doc.page_content) > 500 else ""),
                    source=doc.metadata.get("source"),
                    score=float(score) if isinstance(score, (int, float)) else None,
                )
            )

        # 没有引用到任何证据时，压低置信度，减少“高置信度无证据”输出。
        if not evidences:
            conf = min(conf, 0.3)
        result.append(
            SWOTItem(text=text, confidence=conf, evidences=evidences)
        )
    return result


def generate_swot(query: str, top_k: int = 10) -> tuple[SWOTResult, List[tuple]]:
    """
    生成 SWOT 分析的主入口。

    步骤：
      1. 调用 query_rag(query, top_k)，得到回答与检索文档。
      2. 用「参考文档 + 结构化 JSON 要求」再调一次 LLM（或复用 RAG 的 context），
         得到 strengths/weaknesses/opportunities/threats 列表及 confidence。
      3. 将检索到的文档作为证据池，为每项附上证据列表。
      4. 返回 SWOTResult 与原始 docs_with_score（供调试或进一步证据追溯）。

    返回：(SWOTResult, docs_with_score)
    """
    # 使用 RAG 检索与上下文
    answer, docs_with_score = query_rag(query, top_k=top_k, return_sources=True)
    if not docs_with_score:
        return (
            SWOTResult(
                strengths=[],
                weaknesses=[],
                opportunities=[],
                threats=[],
            ),
            [],
        )

    context = "\n\n".join(
        f"[{i+1}] (来源: {d.metadata.get('source', 'unknown')}, 相关度: {doc_score:.4f})\n{d.page_content[:1200]}"
        for i, (d, doc_score) in enumerate(docs_with_score)
    )

    llm = _get_llm()
    prompt = _swot_prompt(context, query)
    response = llm.invoke(
        [
            SystemMessage(
                content="你必须严格基于提供文档作答。禁止臆测和补充文档外事实。"
            ),
            HumanMessage(content=prompt),
        ]
    )
    raw = response.content if hasattr(response, "content") else str(response)

    data = _parse_swot_json(raw)
    if not data:
        # 解析失败时返回占位结果
        return (
            SWOTResult(
                strengths=[SWOTItem(text="解析失败，请查看原始检索结果。", confidence=0.0, evidences=[])],
                weaknesses=[],
                opportunities=[],
                threats=[],
            ),
            docs_with_score,
        )

    strengths = _attach_evidences(
        data.get("strengths", []), docs_with_score
    )
    weaknesses = _attach_evidences(
        data.get("weaknesses", []), docs_with_score
    )
    opportunities = _attach_evidences(
        data.get("opportunities", []), docs_with_score
    )
    threats = _attach_evidences(
        data.get("threats", []), docs_with_score
    )

    return (
        SWOTResult(
            strengths=strengths,
            weaknesses=weaknesses,
            opportunities=opportunities,
            threats=threats,
        ),
        docs_with_score,
    )
