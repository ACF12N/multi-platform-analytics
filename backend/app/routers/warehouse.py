"""数仓数据管理接口：表清单 / 表结构与数据概况 / 分页预览。

纯 SQL 实现，不经过大模型；只读引擎执行，表名以 information_schema 白名单校验。
"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text

from app.agent.dw import _json_safe
from app.database import dw_engine

router = APIRouter(tags=["数据管理"])

TEMPORAL_TYPES = {"date", "datetime", "timestamp", "time", "year"}


def _table_meta() -> list:
    """当前库全部基表 [(name, comment)]，作为表名白名单。"""
    with dw_engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT TABLE_NAME, TABLE_COMMENT FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE = 'BASE TABLE' "
                "ORDER BY TABLE_NAME"
            )
        ).fetchall()
    return [(r[0], r[1] or "") for r in rows]


def _require_table(name: str) -> str:
    if name not in {m[0] for m in _table_meta()}:
        raise HTTPException(status_code=404, detail="表不存在")
    return name


def _columns(name: str) -> list:
    """[(column_name, column_type, column_key, comment, data_type)] 按物理顺序。"""
    with dw_engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT COLUMN_NAME, COLUMN_TYPE, COLUMN_KEY, COLUMN_COMMENT, DATA_TYPE "
                "FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :t "
                "ORDER BY ORDINAL_POSITION"
            ),
            {"t": name},
        ).fetchall()
    return [(r[0], r[1], r[2] or "", r[3] or "", r[4]) for r in rows]


@router.get("/tables", summary="数仓表清单（含精确行数与表注释）")
def list_tables():
    meta = _table_meta()
    if not meta:
        raise HTTPException(status_code=404, detail="数仓为空")
    names = [m[0] for m in meta]
    union = " UNION ALL ".join(f"SELECT '{n}' AS t, COUNT(*) AS c FROM `{n}`" for n in names)
    with dw_engine.connect() as conn:
        counts = {r[0]: int(r[1]) for r in conn.execute(text(union)).fetchall()}
    tables = [
        {"name": n, "comment": c, "row_count": counts.get(n, 0)}
        for n, c in meta
    ]
    return {
        "code": 0,
        "msg": "操作成功",
        "data": {"tables": tables, "table_count": len(tables), "total_rows": sum(counts.values())},
    }


@router.get("/tables/{name}", summary="表结构与数据概况（字段/键/注释/空值/时间范围）")
def table_overview(name: str):
    name = _require_table(name)
    cols = _columns(name)
    if not cols:
        raise HTTPException(status_code=404, detail="表无字段")
    comment = dict(_table_meta()).get(name, "")

    # 一次聚合：总行数 + 每列空值数 + 时间列 min/max
    sel = ["COUNT(*) AS total_rows"]
    temporal_idx = []
    for i, (cn, _ct, _ck, _cm, dt) in enumerate(cols):
        sel.append(f"SUM(`{cn}` IS NULL) AS n{i}")
        if dt in TEMPORAL_TYPES:
            temporal_idx.append(i)
            sel.append(f"MIN(`{cn}`) AS lo{i}")
            sel.append(f"MAX(`{cn}`) AS hi{i}")
    sql = f"SELECT {', '.join(sel)} FROM `{name}`"
    with dw_engine.connect() as conn:
        agg = conn.execute(text(sql)).mappings().first()

    columns = []
    for i, (cn, ct, ck, cm, dt) in enumerate(cols):
        item = {
            "name": cn,
            "type": ct,
            "key": ck,
            "comment": cm,
            "null_count": int(agg[f"n{i}"] or 0),
        }
        if i in temporal_idx:
            item["min"] = _json_safe(agg[f"lo{i}"])
            item["max"] = _json_safe(agg[f"hi{i}"])
        columns.append(item)
    return {
        "code": 0,
        "msg": "操作成功",
        "data": {
            "name": name,
            "comment": comment,
            "total_rows": int(agg["total_rows"]),
            "columns": columns,
        },
    }


@router.get("/tables/{name}/rows", summary="分页预览表数据（每页最多 100 行）")
def table_rows(
    name: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
):
    name = _require_table(name)
    cols = _columns(name)
    if not cols:
        raise HTTPException(status_code=404, detail="表无字段")
    order_col = next((c[0] for c in cols if c[2] == "PRI"), cols[0][0])

    with dw_engine.connect() as conn:
        total = int(conn.execute(text(f"SELECT COUNT(*) FROM `{name}`")).scalar())
        rows = conn.execute(
            text(
                f"SELECT * FROM `{name}` ORDER BY `{order_col}` "
                "LIMIT :lim OFFSET :off"
            ),
            {"lim": page_size, "off": (page - 1) * page_size},
        ).mappings().all()

    data = [
        {k: _json_safe(v) for k, v in dict(r).items()}
        for r in rows
    ]
    return {
        "code": 0,
        "msg": "操作成功",
        "data": {
            "name": name,
            "total": total,
            "page": page,
            "page_size": page_size,
            "columns": [c[0] for c in cols],
            "rows": data,
        },
    }
