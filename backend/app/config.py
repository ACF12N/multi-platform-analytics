"""全局配置：统一从 backend/.env 读取，所有可调参数集中在此。"""
from __future__ import annotations

import os
import re
from pathlib import Path

from dotenv import load_dotenv

# 加载 backend/.env（显式路径，不依赖工作目录）
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _get_bool(key: str, default: bool = False) -> bool:
    return os.getenv(key, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _get_int(key: str, default: int) -> int:
    try:
        return int(os.getenv(key, default))
    except (TypeError, ValueError):
        return default


def _get_list(key: str, default: list[str]) -> list[str]:
    raw = os.getenv(key, "")
    items = [x.strip() for x in re.split(r"[,，;；]", raw) if x.strip()]
    return items or default


class Settings:
    # 大模型（DeepSeek，OpenAI 兼容协议）
    LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
    LLM_API_KEY = os.getenv("LLM_API_KEY", "")
    LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2") or "0.2")
    LLM_TIMEOUT = _get_int("LLM_TIMEOUT", 25)

    # 数据库（完整 SQLAlchemy URL，应用库读写 / 数仓库只读）
    APP_DB_URL = os.getenv("APP_DB_URL", "")
    DW_DB_URL = os.getenv("DW_DB_URL", "")

    # SQL 保护
    SQL_ROW_LIMIT = _get_int("SQL_ROW_LIMIT", 1000)
    SQL_TIMEOUT_MS = _get_int("SQL_TIMEOUT_MS", 10000)
    SQL_MAX_RETRY = _get_int("SQL_MAX_RETRY", 2)

    # CSV 导入
    IMPORT_MAX_ROWS = _get_int("IMPORT_MAX_ROWS", 20000)

    # Agent
    AGENT_MAX_STEPS = _get_int("AGENT_MAX_STEPS", 6)
    MEMORY_TURNS = _get_int("MEMORY_TURNS", 10)

    # 对外 OpenAI 兼容接口（OPENAPI_KEY 未配置 = 开放访问，配置后要求 Bearer）
    OPENAPI_KEY = os.getenv("OPENAPI_KEY", "")

    # 鉴权（复刻若依：校验 JWT + Redis 登录态）
    AUTH_ENABLED = _get_bool("AUTH_ENABLED", True)
    JWT_SECRET = os.getenv("JWT_SECRET", "")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
    REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/2")

    # 推荐问题
    SUGGESTIONS = _get_list(
        "SUGGESTIONS",
        [
            "各平台GMV和退款率对比",
            "2026年上半年每月GMV趋势",
            "销售额Top10的商品有哪些",
            "各平台佣金成本和结算净额",
            "一级类目在各平台的GMV分布",
            "抖音直播时段的订单占比",
        ],
    )

    @property
    def dw_write_url(self) -> str:
        """数仓写连接 URL：复用应用库的管理账号，仅把库名换成数仓。

        读写分离设计：问数链路走只读账号（DW_DB_URL），
        CSV 导入链路走管理账号（与 APP_DB_URL 同凭据），互不影响。
        """
        base, _, query = self.APP_DB_URL.partition("?")
        head, _, _dbname = base.rpartition("/")
        return f"{head}/{self._dw_db_name()}" + (f"?{query}" if query else "")

    def _dw_db_name(self) -> str:
        base = self.DW_DB_URL.partition("?")[0]
        return base.rpartition("/")[2]

    @property
    def llm_key_configured(self) -> bool:
        """LLM API Key 是否已正确填写（非空、非占位符、不含非 ASCII 字符）。"""
        key = (self.LLM_API_KEY or "").strip()
        if not key or "请替换" in key:
            return False
        return re.fullmatch(r"[\x20-\x7E]+", key) is not None


settings = Settings()
