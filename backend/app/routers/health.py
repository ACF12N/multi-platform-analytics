"""健康检查接口：部署自检与论文第6章接口测试的基准用例。"""
from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    """服务存活探针，返回若依风格 {code, msg}。"""
    return {"code": 0, "msg": "ok"}
