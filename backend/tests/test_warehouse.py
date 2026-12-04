"""数据管理接口测试（真实只读库，不经过大模型）。"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

EXPECTED_TABLES = {
    "dim_category", "dim_customer", "dim_platform", "dim_product",
    "dim_store", "fact_order_items", "fact_orders", "fact_settlement",
}


def test_tables_list():
    r = client.get("/tables")
    assert r.status_code == 200
    data = r.json()["data"]
    names = {t["name"] for t in data["tables"]}
    assert names == EXPECTED_TABLES
    assert data["table_count"] == 8
    assert data["total_rows"] > 70000  # 8 表合计约 76,925 行
    for t in data["tables"]:
        assert t["row_count"] > 0
        assert isinstance(t["comment"], str)


def test_table_overview_structure_and_profile():
    r = client.get("/tables/fact_orders")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["name"] == "fact_orders"
    assert data["total_rows"] > 15000
    cols = {c["name"]: c for c in data["columns"]}
    # 主键与关键业务列
    assert cols["order_id"]["key"] == "PRI"
    assert "order_status" in cols and "payment_amount" in cols
    # 每列都有空值统计；时间列带 min/max
    assert all("null_count" in c for c in cols.values())
    assert "min" in cols["order_date"] and "max" in cols["order_date"]
    assert cols["order_date"]["null_count"] == 0


def test_table_rows_pagination():
    r = client.get("/tables/fact_orders/rows", params={"page": 2, "page_size": 50})
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["page"] == 2 and data["page_size"] == 50
    assert data["total"] > 15000
    assert len(data["rows"]) == 50
    assert data["columns"][0] == "order_id"  # 列序与物理结构一致
    # 主键升序分页稳定：第二页首行 id > 第一页末行
    r1 = client.get("/tables/fact_orders/rows", params={"page": 1, "page_size": 50})
    last_p1 = r1.json()["data"]["rows"][-1]["order_id"]
    assert data["rows"][0]["order_id"] > last_p1


def test_rows_page_size_cap():
    r = client.get("/tables/dim_store/rows", params={"page_size": 101})
    assert r.status_code == 400  # le=100
    r = client.get("/tables/dim_store/rows", params={"page_size": 100})
    assert r.status_code == 200
    data = r.json()["data"]
    assert len(data["rows"]) == data["total"] <= 100  # 小表一次全返回


def test_unknown_table_404():
    # 会路由到 /tables/{name} 的注入串：必须被白名单挡下并给出业务 404
    for bad in ["no_such_table", "fact_orders;DROP TABLE x",
                "fact_orders WHERE 1=1--"]:
        r = client.get(f"/tables/{bad}")
        assert r.status_code == 404, bad
        assert r.json()["msg"] == "表不存在"
    # ".." 会被 HTTP 客户端归一化成 /etc/passwd，到不了本路由，只要求 404
    assert client.get("/tables/../etc/passwd").status_code == 404


def test_page_beyond_range_returns_empty():
    total = next(
        t["row_count"]
        for t in client.get("/tables").json()["data"]["tables"]
        if t["name"] == "dim_store"
    )
    r = client.get("/tables/dim_store/rows", params={"page": 99})
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["rows"] == [] and data["total"] == total and data["page"] == 99
