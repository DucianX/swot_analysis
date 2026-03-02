"""
应用入口 — main.py

做什么：
  创建 FastAPI 应用，挂载 /api 下的路由，并配置 CORS 等，
  作为「GenAI 市场分析系统」的 HTTP 服务入口。

怎么做：
  使用 FastAPI() 创建 app，include_router 挂载 src.api.routes 中的 router，
  通过 uvicorn main:app 启动。

为什么：
  单一入口便于部署与维护；所有接口集中在 /api 下，便于与前端或网关配合。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import router

app = FastAPI(
    title="GenAI 市场分析系统 — SWOT 自动化分析",
    description="基于 RAG + OpenSearch + OpenAI 的行业报告 SWOT 分析 API，支持置信度与证据追溯。",
    version="1.0.0",
)

# 允许前端跨域调用（按需调整 origins）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def root():
    """根路径：简要说明与文档链接。"""
    return {
        "service": "GenAI 市场分析系统",
        "docs": "/docs",
        "health": "/api/health",
        "ingest": "POST /api/ingest",
        "search": "POST /api/search",
        "swot": "POST /api/swot",
    }
