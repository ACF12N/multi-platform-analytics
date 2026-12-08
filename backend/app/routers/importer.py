"""CSV 订单数据导入：编码识别 → 字段校验 → 维度一致性校验 → 批量入库。

设计要点：
- 写入使用管理账号连接（dw_write_engine），问数链路仍走只读账号，读写分离；
- order_no / platform_order_no 唯一键去重（INSERT IGNORE），重复行计入 duplicate；
- 维度外键（平台/店铺/客户）先加载到内存做一致性校验，错误行带行号返回；
- 支持 utf-8-sig / utf-8 / gb18030 三种编码（平台后台导出常见 gb18030）。
"""
from __future__ import annotations

import csv
import io
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Tuple

from fastapi import APIRouter, File, HTTPException, UploadFile
from sqlalchemy import text

from app import cleaning
from app.config import settings
from app.database import dw_engine, dw_write_engine

router = APIRouter(tags=["数据导入"])

# 事实表必填列（NOT NULL 且无默认值）
REQUIRED_COLS = [
    "order_no", "platform_order_no", "customer_id", "platform_id", "store_id",
    "order_status", "settlement_status", "payment_amount", "order_date",
]
OPTIONAL_INT = ["payment_method"]
OPTIONAL_DEC = ["total_amount", "discount_amount"]
OPTIONAL_DT = ["pay_date", "finish_date"]
# 入库列固定顺序（可选列缺省时给默认值）
INSERT_COLS = REQUIRED_COLS + OPTIONAL_DEC + OPTIONAL_INT + OPTIONAL_DT

MAX_ERRORS = 20
MAX_FILE_BYTES = 10 * 1024 * 1024
_DT_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d")


def decode_csv(raw: bytes) -> str:
    """按 utf-8-sig → utf-8 → gb18030 顺序尝试解码。"""
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _to_int(v: str) -> int:
    return int(str(v).strip())


def _to_dec(v: str) -> Decimal:
    d = Decimal(str(v).strip().replace(",", ""))
    if d < 0:
        raise ValueError("金额不能为负数")
    return d


def _to_dt(v: str) -> datetime:
    s = str(v).strip()
    for fmt in _DT_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    raise ValueError(f"时间格式不支持: {s}")


def load_dim_ids() -> Tuple[set, set, set]:
    """加载平台/店铺/客户维度主键集合，用于外键一致性校验。"""
    with dw_engine.connect() as conn:
        platforms = {int(r[0]) for r in conn.execute(text("SELECT platform_id FROM dim_platform"))}
        stores = {int(r[0]) for r in conn.execute(text("SELECT store_id FROM dim_store"))}
        customers = {int(r[0]) for r in conn.execute(text("SELECT customer_id FROM dim_customer"))}
    return platforms, stores, customers


def validate_rows(
    header: List[str], rows: List[Dict[str, str]], dims: Tuple[set, set, set]
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], int]:
    """逐行校验。

    返回 (可入库行, 错误示例列表, 失败总行数)。
    错误示例最多保留 MAX_ERRORS 条，均带 CSV 行号（表头为第 1 行）。
    """
    missing = [c for c in REQUIRED_COLS if c not in (header or [])]
    if missing:
        raise ValueError(f"缺少必需列: {', '.join(missing)}")

    platforms, stores, customers = dims
    valid: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []
    failed = 0

    for line_no, row in enumerate(rows, start=2):
        try:
            item: Dict[str, Any] = {}
            for col in REQUIRED_COLS:
                v = (row.get(col) or "").strip()
                if v == "":
                    raise ValueError(f"{col} 不能为空")
                item[col] = v

            for col in ("customer_id", "platform_id", "store_id", "order_status", "settlement_status"):
                item[col] = _to_int(item[col])

            if item["platform_id"] not in platforms:
                raise ValueError(f"platform_id {item['platform_id']} 不在平台维度中")
            if item["store_id"] not in stores:
                raise ValueError(f"store_id {item['store_id']} 不在店铺维度中")
            if item["customer_id"] not in customers:
                raise ValueError(f"customer_id {item['customer_id']} 不在客户维度中")
            if not 0 <= item["order_status"] <= 5:
                raise ValueError("order_status 需在 0~5 之间")
            if not 0 <= item["settlement_status"] <= 3:
                raise ValueError("settlement_status 需在 0~3 之间")

            item["payment_amount"] = _to_dec(item["payment_amount"])
            item["order_date"] = _to_dt(item["order_date"])

            pm = (row.get("payment_method") or "").strip()
            item["payment_method"] = _to_int(pm) if pm else None
            if item["payment_method"] is not None and not 1 <= item["payment_method"] <= 4:
                raise ValueError("payment_method 需在 1~4 之间")

            for col in OPTIONAL_DEC:
                v = (row.get(col) or "").strip()
                item[col] = _to_dec(v) if v else Decimal("0")
            for col in OPTIONAL_DT:
                v = (row.get(col) or "").strip()
                item[col] = _to_dt(v) if v else None

            valid.append(item)
        except InvalidOperation:
            failed += 1
            if len(errors) < MAX_ERRORS:
                errors.append({"line": line_no, "reason": "金额格式无法解析"})
        except ValueError as exc:
            failed += 1
            if len(errors) < MAX_ERRORS:
                errors.append({"line": line_no, "reason": str(exc)})

    return valid, errors, failed


@router.post("/import/orders", summary="CSV 订单导入")
async def import_orders(file: UploadFile = File(...)) -> Dict[str, Any]:
    raw = await file.read()
    if len(raw) == 0:
        raise HTTPException(400, "上传的文件为空")
    if len(raw) > MAX_FILE_BYTES:
        raise HTTPException(400, "文件不能超过 10MB")

    content = decode_csv(raw)
    reader = csv.DictReader(io.StringIO(content))
    header = list(reader.fieldnames or [])
    rows = list(reader)
    if not rows:
        raise HTTPException(400, "CSV 没有数据行（至少需要表头 + 1 行数据）")
    if len(rows) > settings.IMPORT_MAX_ROWS:
        raise HTTPException(400, f"单次最多导入 {settings.IMPORT_MAX_ROWS} 行，当前 {len(rows)} 行")

    rows, clean_report = cleaning.clean_rows(rows)
    try:
        valid, errors, failed = validate_rows(header, rows, load_dim_ids())
    except ValueError as exc:
        raise HTTPException(400, str(exc))

    # 修不了的行 → unknown 清单（离线规则发现的原料，不阻塞导入）
    for e in errors:
        idx = e["line"] - 2
        src = rows[idx] if 0 <= idx < len(rows) else {}
        clean_report["unknown"].append({
            "line": e["line"],
            "reason": e["reason"],
            "row": {k: v for k, v in src.items() if v not in (None, "")},
        })

    if not valid:
        sample = errors[0]["reason"] if errors else "未知原因"
        raise HTTPException(400, f"全部 {len(rows)} 行校验失败，示例（第 {errors[0]['line'] if errors else '-'} 行）：{sample}")

    placeholders = ", ".join(f":{c}" for c in INSERT_COLS)
    insert_sql = f"INSERT IGNORE INTO fact_orders ({', '.join(INSERT_COLS)}) VALUES ({placeholders})"
    params = [{c: item[c] for c in INSERT_COLS} for item in valid]
    with dw_write_engine.begin() as conn:
        cursor = conn.execute(text(insert_sql), params)
        imported = int(cursor.rowcount or 0)

    duplicate = len(valid) - imported
    return {
        "code": 0,
        "msg": "导入完成",
        "data": {
            "total": len(rows),
            "valid": len(valid),
            "imported": imported,
            "duplicate": duplicate,
            "failed": failed,
            "errors": errors,
            "cleaning": clean_report,
        },
    }
