"""
API 路由 — routes.py

做什么：
  使用 FastAPI 提供 REST 接口，对应简历中的「FastAPI」技术栈：
  - 健康检查
  - 文档入库（指定路径后加载并写入 OpenSearch）
  - 语义检索（用于调试或前端展示）
  - 生成 SWOT 分析（核心能力：置信度 + 证据追溯）

怎么做：
  每个能力一个或两个端点，请求/响应使用 Pydantic 模型（schemas），
  内部调用 ingestion、vector_store、rag、analysis 模块。

为什么：
  API 层统一入口，便于前端或其它系统集成，实现「自动化市场分析工作流」。
"""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from src.models.schemas import (
    IngestRequest,
    SearchRequest,
    SearchResponse,
    SearchResultItem,
    SWOTRequest,
    SWOTResponse,
    SWOTResult,
)
from src.ingestion.document_loader import load_and_split_documents
from src.vector_store.opensearch_store import add_documents, search_similar
from src.rag.rag_pipeline import query_rag
from src.analysis.swot_analyzer import generate_swot

router = APIRouter(prefix="/api", tags=["GenAI 市场分析"])


@router.get("/health")
def health():
    """健康检查，用于负载均衡或运维探测。"""
    return {"status": "ok", "service": "swot-genai"}


@router.post("/ingest")
def ingest(body: IngestRequest):
    """
    文档入库：根据 path 加载并分块文档，写入 OpenSearch。
    path 可为相对项目根的路径（如 sample_docs）或绝对路径。
    """
    path = body.path.strip()
    if not path:
        raise HTTPException(status_code=400, detail="path 不能为空")

    # 若为相对路径，相对于项目根
    root = Path(__file__).resolve().parents[2]
    if not Path(path).is_absolute():
        path = str(root / path)

    docs = load_and_split_documents(path)
    if not docs:
        raise HTTPException(
            status_code=400,
            detail=f"路径下未找到可加载的文档（支持 .pdf / .txt / .md）: {body.path}",
        )

    ids = add_documents(docs)
    if ids is None:
        raise HTTPException(status_code=500, detail="写入 OpenSearch 失败")

    return {
        "message": "入库成功",
        "chunks_ingested": len(ids),
        "path": body.path,
    }


@router.post("/search", response_model=SearchResponse)
def search(body: SearchRequest):
    """语义检索：根据 query 在 OpenSearch 中检索最相关的 top_k 条文档。"""
    results_with_score = search_similar(body.query, k=body.top_k)
    items = [
        SearchResultItem(
            content=doc.page_content,
            source=doc.metadata.get("source"),
            score=float(score) if isinstance(score, (int, float)) else None,
        )
        for doc, score in results_with_score
    ]
    return SearchResponse(results=items, total=len(items))


@router.post("/swot", response_model=SWOTResponse)
def swot_analysis(body: SWOTRequest):
    """
    生成 SWOT 分析：基于 RAG 检索行业/市场相关文档，生成结构化 SWOT，
    并为每项提供置信度与证据追溯。
    """
    try:
        analysis_result, _ = generate_swot(body.query, top_k=body.top_k)
        return SWOTResponse(
            query=body.query,
            analysis=analysis_result,
            message="分析完成，请查看各条目的 confidence 与 evidences。",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"SWOT 生成失败: {str(e)}")
