# api 包：FastAPI 路由
# 做什么：暴露健康检查、入库、语义检索、SWOT 分析等 HTTP 接口
from src.api.routes import router

__all__ = ["router"]
