"""数据库连接池：应用库（读写会话）与数仓库（只读查询）双引擎。"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

_ENGINE_OPTS = dict(pool_pre_ping=True, pool_recycle=3600, future=True)

app_engine = create_engine(settings.APP_DB_URL, **_ENGINE_OPTS)
dw_engine = create_engine(settings.DW_DB_URL, **_ENGINE_OPTS)
# 数仓写引擎：仅 CSV 导入使用（管理账号），问数链路永远走上面的只读引擎
dw_write_engine = create_engine(settings.dw_write_url, **_ENGINE_OPTS)

AppSessionLocal = sessionmaker(
    bind=app_engine, autoflush=False, expire_on_commit=False, future=True
)


@contextmanager
def app_session() -> Iterator[Session]:
    """应用库会话：正常提交，异常回滚，始终关闭。"""
    session = AppSessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
