"""CSV 导入 / 报表导出 / sql_text 落库 测试（真实数据库，用例数据自动清理）。"""
from __future__ import annotations

import csv
import io
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import text

from app import dao
from app.database import app_engine, dw_engine, dw_write_engine
from app.main import create_app

client = TestClient(create_app())
_PREFIX = "UTIMP"  # 测试订单号前缀，便于清理


def _dim_ids():
    with dw_engine.connect() as conn:
        platform = int(conn.execute(text("SELECT platform_id FROM dim_platform LIMIT 1")).scalar())
        store = int(conn.execute(text("SELECT store_id FROM dim_store LIMIT 1")).scalar())
        customer = int(conn.execute(text("SELECT customer_id FROM dim_customer LIMIT 1")).scalar())
    return platform, store, customer


def _csv_bytes(header: list, rows: list) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue().encode("utf-8-sig")


def _cleanup_orders():
    with dw_write_engine.begin() as conn:
        conn.execute(
            text("DELETE FROM fact_orders WHERE order_no LIKE :p OR platform_order_no LIKE :p"),
            {"p": f"{_PREFIX}%"},
        )


def _cleanup_session(session_id: str):
    with app_engine.begin() as conn:
        conn.execute(
            text("DELETE FROM ai_analysis_message WHERE session_id = :s"), {"s": session_id}
        )
        conn.execute(text("DELETE FROM ai_analysis_session WHERE session_id = :s"), {"s": session_id})


# ---------------- 报表导出 ----------------

def test_export_csv_basic():
    resp = client.post(
        "/export/csv",
        json={"sql": "SELECT platform_id, platform_code FROM dim_platform ORDER BY platform_id", "title": "平台维度"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.headers["content-type"].startswith("text/csv")
    assert "filename*=" in resp.headers["content-disposition"]
    body = resp.content.decode("utf-8")
    assert body.startswith("\ufeff")  # Excel BOM
    lines = body.strip().splitlines()
    assert lines[0].lstrip("\ufeff") == "platform_id,platform_code"
    assert len(lines) == 5  # 表头 + 4 平台


def test_export_csv_rejects_write_sql():
    for bad in ("UPDATE dim_platform SET platform_code='X'", "DELETE FROM dim_platform",
                "SELECT 1; DROP TABLE dim_platform"):
        resp = client.post("/export/csv", json={"sql": bad})
        assert resp.status_code == 400, bad
        assert "SELECT" in resp.json()["msg"]  # 守卫文案：只允许 SELECT 查询 / 单条语句


def test_export_csv_rejects_cte_on_57():
    resp = client.post("/export/csv", json={"sql": "WITH x AS (SELECT 1) SELECT * FROM x"})
    assert resp.status_code == 400
    assert "MySQL 5.7" in resp.json()["msg"]


# ---------------- CSV 导入 ----------------

def test_import_orders_roundtrip():
    _cleanup_orders()
    platform, store, customer = _dim_ids()
    order_no = f"{_PREFIX}-{uuid.uuid4().hex[:10]}"
    header = ["order_no", "platform_order_no", "customer_id", "platform_id", "store_id",
              "order_status", "settlement_status", "payment_amount", "order_date"]
    row = [order_no, f"P-{order_no}", str(customer), str(platform), str(store),
           "1", "1", "99.50", "2026-11-01 10:00:00"]
    resp = client.post("/import/orders", files={"file": ("t.csv", _csv_bytes(header, [row]), "text/csv")})
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["total"] == 1 and data["imported"] == 1 and data["failed"] == 0

    # 重复导入同一行（唯一键）→ imported=0, duplicate=1
    resp2 = client.post("/import/orders", files={"file": ("t.csv", _csv_bytes(header, [row]), "text/csv")})
    assert resp2.status_code == 200
    assert resp2.json()["data"]["imported"] == 0
    assert resp2.json()["data"]["duplicate"] == 1
    _cleanup_orders()


def test_import_orders_missing_column():
    resp = client.post(
        "/import/orders",
        files={"file": ("t.csv", _csv_bytes(["order_no", "order_date"], [["X1", "2026-01-01"]]), "text/csv")},
    )
    assert resp.status_code == 400
    assert "缺少必需列" in resp.json()["msg"]


def test_import_orders_bad_rows_reported_with_line():
    _cleanup_orders()
    platform, store, customer = _dim_ids()
    header = ["order_no", "platform_order_no", "customer_id", "platform_id", "store_id",
              "order_status", "settlement_status", "payment_amount", "order_date"]
    bad_fk = [f"{_PREFIX}-bad", "P-BAD", "999999999", str(platform), str(store),
              "1", "1", "10", "2026-01-01"]
    resp = client.post("/import/orders", files={"file": ("t.csv", _csv_bytes(header, [bad_fk]), "text/csv")})
    assert resp.status_code == 400
    assert "校验失败" in resp.json()["msg"]
    _cleanup_orders()


def test_import_orders_empty_file():
    resp = client.post("/import/orders", files={"file": ("t.csv", b"", "text/csv")})
    assert resp.status_code == 400
    assert "为空" in resp.json()["msg"]


# ---------------- sql_text 落库 ----------------

def test_message_sql_text_roundtrip():
    sid = dao.create_session(user_id=1)["session_id"]
    try:
        mid = dao.add_message(sid, "assistant", "回答", None, "SELECT 1")
        msgs = dao.list_messages(sid)
        hit = [m for m in msgs if m["message_id"] == mid]
        assert hit and hit[0]["sql"] == "SELECT 1"
        # 未传 sql_text 时为 None
        mid2 = dao.add_message(sid, "user", "提问")
        msgs2 = dao.list_messages(sid)
        hit2 = [m for m in msgs2 if m["message_id"] == mid2]
        assert hit2 and hit2[0]["sql"] is None
    finally:
        _cleanup_session(sid)
