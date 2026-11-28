"""结果集格式化与类型转换测试（S4）。"""
import datetime
from decimal import Decimal

from app.agent.dw import QueryResult, _json_safe, to_markdown_table


def test_json_safe_conversions():
    assert _json_safe(Decimal("12.34")) == 12.34
    assert _json_safe(datetime.datetime(2026, 1, 2, 3, 4, 5)) == "2026-01-02 03:04:05"
    assert _json_safe(datetime.date(2026, 1, 2)) == "2026-01-02"
    assert _json_safe(datetime.timedelta(seconds=90)) == "0:01:30"
    assert _json_safe(b"ab") == "ab"
    assert _json_safe("文本") == "文本"
    assert _json_safe(7) == 7


def test_markdown_empty_columns():
    r = QueryResult(columns=[], rows=[], sql="SELECT 1")
    assert "没有返回列" in to_markdown_table(r)


def test_markdown_empty_rows():
    r = QueryResult(columns=["a"], rows=[], sql="SELECT 1")
    assert "0 行" in to_markdown_table(r)


def test_markdown_table_shape_and_truncation():
    rows = [{"id": i, "name": f"n{i}"} for i in range(60)]
    r = QueryResult(columns=["id", "name"], rows=rows, sql="SELECT")
    out = to_markdown_table(r, max_rows=50)
    lines = out.splitlines()
    assert lines[0] == "| id | name |"
    assert lines[1] == "| --- | --- |"
    assert lines[2] == "| 0 | n0 |"
    assert lines[51] == "| 49 | n49 |"  # 表头2 + 50行数据
    assert "仅展示前 50 行" in out
