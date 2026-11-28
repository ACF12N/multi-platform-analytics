"""数仓只读查询执行（使用独立的只读连接池 dw_engine）。"""
from __future__ import annotations

import datetime
import logging
from decimal import Decimal
from typing import Any, Dict, List

from sqlalchemy import text

from app.agent.guard import check_and_wrap
from app.config import settings
from app.database import dw_engine

logger = logging.getLogger(__name__)


class QueryResult:
    """一次成功查询的结果。"""

    def __init__(self, columns: List[str], rows: List[Dict[str, Any]], sql: str):
        self.columns = columns
        self.rows = rows
        self.sql = sql


def _json_safe(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime.datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, datetime.date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, datetime.timedelta):
        return str(value)
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def run_select(sql: str) -> QueryResult:
    """校验 -> 执行只读 SQL -> 返回 JSON 安全的结果集。失败抛出异常。"""
    guard = check_and_wrap(sql, settings.SQL_ROW_LIMIT, settings.SQL_TIMEOUT_MS)
    if not guard.ok:
        raise PermissionError(guard.error)

    with dw_engine.connect() as conn:
        cursor = conn.execute(text(guard.sql))
        columns = list(cursor.keys()) if cursor.returns_rows else []
        raw_rows = cursor.fetchall() if cursor.returns_rows else []

    rows: List[Dict[str, Any]] = []
    for row in raw_rows:
        rows.append({col: _json_safe(val) for col, val in zip(columns, row)})
    logger.info("数仓查询成功，返回 %d 行，SQL: %s", len(rows), guard.sql[:500])
    return QueryResult(columns=columns, rows=rows, sql=guard.sql)


def to_markdown_table(result: QueryResult, max_rows: int = 50) -> str:
    """把结果集转成 Markdown 表格字符串，供大模型阅读。"""
    if not result.columns:
        return "查询执行成功，但没有返回列。"
    if not result.rows:
        return "查询执行成功，但结果为空（0 行）。"

    shown = result.rows[:max_rows]
    header = "| " + " | ".join(result.columns) + " |"
    divider = "| " + " | ".join(["---"] * len(result.columns)) + " |"
    body = []
    for row in shown:
        body.append("| " + " | ".join(str(row.get(col, "")) for col in result.columns) + " |")
    text_block = "\n".join([header, divider] + body)
    if len(result.rows) > max_rows:
        text_block += f"\n\n（结果共 {len(result.rows)} 行，仅展示前 {max_rows} 行）"
    return text_block
