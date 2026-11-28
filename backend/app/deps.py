"""FastAPI 公共依赖：登录校验。"""
from fastapi import Header, HTTPException

from app.security import AuthError, verify_ruoyi_token


async def get_current_user_id(authorization: str = Header(default="")) -> int:
    """从 Authorization: Bearer <若依Token> 解析当前登录用户 ID。"""
    token = authorization.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    try:
        return verify_ruoyi_token(token)
    except AuthError as e:
        raise HTTPException(status_code=401, detail=str(e))
