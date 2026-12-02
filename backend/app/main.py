"""面向多平台经营的电商商家智能数据分析系统 —— 后端服务入口。"""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.routers import chat, exporter, health, importer, openai_api, sessions

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Multi-Platform Analytics API",
        description="NL2SQL 智能数据分析系统后端（论文第5章系统实现）",
        version="0.1.0",
    )
    # 前端（Vue3 开发服务器）跨域访问
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 统一错误格式：{"code": <http状态码>, "msg": <说明>}，与健康检查风格一致
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(status_code=exc.status_code, content={"code": exc.status_code, "msg": str(exc.detail)})

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=400, content={"code": 400, "msg": "请求参数不合法"})

    app.include_router(health.router)
    app.include_router(sessions.router)
    app.include_router(chat.router)
    app.include_router(importer.router)
    app.include_router(exporter.router)
    app.include_router(openai_api.router)
    return app


app = create_app()
