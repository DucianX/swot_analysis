# analysis 包：GenAI 分析 — SWOT 生成、置信度与证据追溯
# 做什么：基于 RAG 结果生成 SWOT 四项，并为每项附置信度与证据
# 对外：generate_swot

from src.analysis.swot_analyzer import generate_swot

__all__ = ["generate_swot"]
