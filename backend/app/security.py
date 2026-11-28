"""鉴权：复用若依的登录态（共享 Redis 校验若依 Token）。

若依 FastAPI 后端的登录态机制（阅读其源码确认，未改动其任何代码）：
1. 登录成功后签发 JWT（HS256），payload 含 user_id / session_id / exp；
2. 同时把完整 JWT 写入 Redis：key = "access_token:{session_id}"，滑动过期；
3. 每次请求：JWT 解码成功，且 Redis 中同 key 的值与请求 Token 完全相等才放行。

本模块严格复刻第 3 步，从而与若依共用一套登录态。
连接信息统一从 REDIS_URL 读取（redis://[:password]@host:port/db）。
"""
import logging

import jwt
import redis

from app.config import settings

logger = logging.getLogger(__name__)

_redis_client = None


class AuthError(Exception):
    """鉴权失败。"""


def get_redis_client():
    """惰性创建 Redis 连接（decode_responses 与若依保持一致）。"""
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_timeout=3,
            socket_connect_timeout=3,
        )
    return _redis_client


def verify_ruoyi_token(token: str) -> int:
    """校验若依 Token，通过则返回 user_id，失败抛出 AuthError。"""
    # 开发开关：AUTH_ENABLED=false 时直接放行（仅限本地联调）
    if not settings.AUTH_ENABLED:
        return 1

    if not token:
        raise AuthError("缺少登录凭证")

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError as e:
        raise AuthError("登录已过期，请重新登录") from e
    except jwt.PyJWTError as e:
        raise AuthError("登录凭证不合法") from e

    user_id = payload.get("user_id")
    session_id = payload.get("session_id")
    if not user_id or not session_id:
        raise AuthError("登录凭证内容不合法")

    try:
        redis_value = get_redis_client().get(f"access_token:{session_id}")
    except redis.RedisError as e:
        logger.error("连接若依 Redis 失败：%s", e)
        raise AuthError("登录态服务暂不可用") from e

    if not redis_value or redis_value != token:
        raise AuthError("登录态已失效，请重新登录")

    return int(user_id)
