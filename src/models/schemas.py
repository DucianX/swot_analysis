"""
数据模型 — schemas.py

做什么：
  定义 API 的请求体、响应体以及内部使用的数据结构（如 SWOT 项、证据、置信度）。
  便于 FastAPI 自动校验请求、生成 OpenAPI 文档，并保证前后端契约一致。

怎么做：
  使用 Pydantic 的 BaseModel 定义类，字段带类型和可选默认值。

为什么：
  类型明确可读、可复用，且与「置信度评分、证据追溯」的产出结构对应。
"""

from typing import Optional
from pydantic import BaseModel, Field


# --- 通用 ---
class EvidenceItem(BaseModel):
    """单条证据：来自某文档某段的引用，用于证据追溯。"""
    content: str = Field(..., description="引用到的文本片段")
    source: Optional[str] = Field(None, description="来源文件名或标识")
    score: Optional[float] = Field(None, description="检索相似度分数")


class SWOTItem(BaseModel):
    """SWOT 中的单项（一条优势/劣势/机会/威胁）。"""
    text: str = Field(..., description="该条目的描述文本")
    confidence: float = Field(..., ge=0, le=1, description="置信度 0~1")
    evidences: list[EvidenceItem] = Field(default_factory=list, description="支撑该条目的证据列表")


class SWOTResult(BaseModel):
    """完整的 SWOT 分析结果，对应简历中的「置信度评分与证据追溯」。"""
    strengths: list[SWOTItem] = Field(default_factory=list)
    weaknesses: list[SWOTItem] = Field(default_factory=list)
    opportunities: list[SWOTItem] = Field(default_factory=list)
    threats: list[SWOTItem] = Field(default_factory=list)


# --- API 请求/响应 ---
class IngestRequest(BaseModel):
    """入库请求：可指定目录或文件路径（相对项目根或绝对路径）。"""
    path: str = Field(..., description="文档目录或单个文件路径")


class SearchRequest(BaseModel):
    """语义检索请求。"""
    query: str = Field(..., description="检索查询文本")
    top_k: int = Field(default=5, ge=1, le=50, description="返回条数")


class SearchResultItem(BaseModel):
    """单条检索结果。"""
    content: str
    source: Optional[str] = None
    score: Optional[float] = None


class SearchResponse(BaseModel):
    """检索接口响应。"""
    results: list[SearchResultItem]
    total: int


class SWOTRequest(BaseModel):
    """请求生成 SWOT 分析。"""
    query: str = Field(
        ...,
        description="分析主题或行业描述，例如：'新能源汽车行业 2024'",
    )
    top_k: int = Field(default=10, ge=1, le=30, description="RAG 检索文档数量")


class SWOTResponse(BaseModel):
    """SWOT 分析接口响应。"""
    query: str
    analysis: SWOTResult
    message: Optional[str] = None
