"""报表导出：把只读查询结果导出为 CSV（UTF-8 BOM，Excel 双击可直接打开）。

复用问数链路的同一套 SQL 守卫与只读连接：导出接口只能执行
SELECT/WITH 白名单语句，行数同样受 SQL_ROW_LIMIT 限制。
"""
from __future__ import annotations

import csv
import io
import re
from datetime import datetime
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.agent.dw import run_select

router = APIRouter(tags=["报表导出"])


class ExportRequest(BaseModel):
    sql: str = Field(min_length=1, max_length=5000)
    title: str = Field(default="报表", max_length=50)


def _safe_filename(title: str) -> str:
    name = re.sub(r'[\\/:*?"<>|\s]+', "_", title).strip("_")
    return (name or "报表")[:40]


def build_csv(columns: list, rows: list) -> str:
    """结果集 → CSV 文本（带 BOM）。"""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(columns)
    for row in rows:
        writer.writerow([row.get(col, "") for col in columns])
    return "\ufeff" + buf.getvalue()


@router.post("/export/csv", summary="导出查询结果为 CSV")
def export_csv(req: ExportRequest) -> Response:
    try:
        result = run_select(req.sql)
    except PermissionError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:  # noqa: BLE001 — 数据库执行错误原样反馈给前端
        raise HTTPException(400, f"查询执行失败: {exc}")

    content = build_csv(result.columns, result.rows)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{_safe_filename(req.title)}_{stamp}.csv"
    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )
