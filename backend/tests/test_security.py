"""鉴权与依赖测试（本地 .env 关闭鉴权：AUTH_ENABLED=false 直接放行）。"""
import pytest

from app.config import settings


@pytest.mark.skipif(settings.AUTH_ENABLED, reason="本地联调关闭鉴权时才测放行路径")
def test_auth_disabled_returns_user_1():
    from app.security import verify_ruoyi_token

    assert verify_ruoyi_token("") == 1
    assert verify_ruoyi_token("any-token") == 1


@pytest.mark.skipif(settings.AUTH_ENABLED, reason="本地联调关闭鉴权时才测放行路径")
def test_dependency_returns_user_1_without_header():
    import asyncio

    from app.deps import get_current_user_id

    assert asyncio.run(get_current_user_id(authorization="")) == 1
    assert asyncio.run(get_current_user_id(authorization="Bearer whatever")) == 1


def test_auth_settings_present():
    # 即使关闭鉴权，密钥与 Redis 地址也应有配置占位（启用时立即可用）
    assert settings.JWT_ALGORITHM == "HS256"
    assert settings.REDIS_URL.startswith("redis://")
