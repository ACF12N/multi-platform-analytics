"""健康检查与运行元信息接口：部署自检与论文第6章接口测试的基准用例。"""
from fastapi import APIRouter

from app.config import settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    """服务存活探针，返回若依风格 {code, msg}。"""
    return {"code": 0, "msg": "ok"}


@router.get("/meta", summary="运行元信息")
async def meta() -> dict:
    """当前配置的大模型 agent，供前端状态栏展示。"""
    return {
        "code": 0,
        "msg": "操作成功",
        "data": {"model": settings.LLM_MODEL, "base_url": settings.LLM_BASE_URL},
    }
