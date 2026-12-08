"""清洗规则单元测试（纯函数）+ 脏数据演示 CSV 整链路预期（只校验不入库）。"""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

from app.cleaning import clean_cell, clean_rows
from app.routers.importer import validate_rows

DEMO_CSV = Path(__file__).resolve().parents[2] / "demo" / "脏数据演示订单.csv"


def test_fullwidth_int():
    v, hits = clean_cell("customer_id", "１２")
    assert v == "12" and "nfkc" in hits


def test_amount_currency_and_separator():
    v, hits = clean_cell("payment_amount", "¥1,299.00")
    assert v == "1299.00"
    assert set(hits) >= {"currency", "thousand_sep"}


def test_amount_quotes_and_spaces():
    v, _ = clean_cell("payment_amount", '" 799.00 "')
    assert v == "799.00"


def test_date_cn():
    v, hits = clean_cell("order_date", "2025年3月7日")
    assert v == "2025-03-07" and "date_cn" in hits


def test_date_us():
    # 月/日/年 默认解释：03/08/2025 = 3月8日；第一段>12 时按 日/月/年
    assert clean_cell("order_date", "03/08/2025")[0] == "2025-03-08"
    assert clean_cell("order_date", "25/08/2025")[0] == "2025-08-25"


def test_date_no_seconds():
    v, hits = clean_cell("order_date", "2025-03-09 09:30")
    assert v == "2025-03-09 09:30:00" and "date_no_seconds" in hits


def test_date_weekday_suffix():
    v, hits = clean_cell("order_date", "2025-03-10（周一）")
    assert v == "2025-03-10"
    assert "nfkc" in hits and "weekday" in hits


def test_date_dot():
    assert clean_cell("order_date", "2025.03.11")[0] == "2025-03-11"


def test_negative_amount_untouched():
    """该拒的照拒：负金额不做任何'好心'修复。"""
    v, hits = clean_cell("payment_amount", "-59.00")
    assert v == "-59.00" and hits == []


def test_garbage_date_untouched():
    v, hits = clean_cell("order_date", "2026-13-45")
    assert v == "2026-13-45" and hits == []


def test_fk_value_untouched():
    """外键越界值不改写：9999 必须仍被校验器拒绝。"""
    v, hits = clean_cell("customer_id", "9999")
    assert v == "9999" and hits == []


def test_empty_and_none_passthrough():
    assert clean_cell("payment_amount", "") == ("", [])
    assert clean_cell("customer_id", None) == (None, [])


@pytest.mark.parametrize(
    "col,s",
    [
        ("customer_id", "１２"),
        ("payment_amount", "¥1,299.00"),
        ("payment_amount", '" 799.00 "'),
        ("order_date", "2025年3月7日"),
        ("order_date", "03/08/2025"),
        ("order_date", "2025-03-09 09:30"),
        ("order_date", "2025-03-10（周一）"),
        ("order_date", "2025.03.11"),
        ("payment_amount", "-59.00"),
        ("order_date", "2026-13-45"),
        ("order_no", " T2025 0001 "),
    ],
)
def test_idempotent(col, s):
    """洗一次和洗两次结果必须一致——报告里的值就是最终入库的值。"""
    once, _ = clean_cell(col, s)
    twice, hits2 = clean_cell(col, once)
    assert twice == once
    assert hits2 == []


def test_report_shape():
    rows = [
        {"order_no": "A1", "payment_amount": "¥10.00", "customer_id": "１"},
        {"order_no": "A2", "payment_amount": "5", "customer_id": "2"},
    ]
    cleaned, report = clean_rows(rows)
    assert len(cleaned) == len(rows)
    assert report["rules"].get("currency") == 1
    assert report["rules"].get("nfkc") == 1
    assert len(report["repaired"]) == 1
    assert report["repaired"][0]["line"] == 2
    assert report["unknown"] == []
    assert report["rule_names"]["currency"] == "剥离货币符号"


def test_dirty_csv_end_to_end():
    """演示 CSV 全链路：清洗 + 校验 → 13 过 6 挂（行15~20 必须继续被拒）。"""
    if not DEMO_CSV.exists():
        pytest.skip("demo CSV 未找到")
    with open(DEMO_CSV, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = list(reader.fieldnames)
        rows = list(reader)

    cleaned, report = clean_rows(rows)
    dims = (set(range(1, 5)), set(range(1, 8)), set(range(1, 501)))
    valid, errors, failed = validate_rows(header, cleaned, dims)

    assert len(rows) == 19
    assert len(valid) == 13 and failed == 6
    assert {e["line"] for e in errors} == {15, 16, 17, 18, 19, 20}
    # 行6~13 共 8 行被修复；行15~20 进 unknown 清单的原料由导入器回填
    assert len(report["repaired"]) == 8
    assert report["rules"].get("nfkc", 0) >= 6   # 行6 五个全角单元 + 行11 括号
