"""SQL 安全守卫单元测试（S3）。

覆盖：拒绝类（空/多语句/非 SELECT/CTE/黑名单）、放行类（字符串与注释
里的关键字、REPLACE 函数）、包装类（LIMIT/Hint/超限重包）、以及
数据集 8 条真实分析查询的无误杀回归。
"""
from pathlib import Path

from app.agent.guard import check_and_wrap

ROW_LIMIT = 1000
TIMEOUT_MS = 10000

_FIXTURE = Path(__file__).parent / "fixtures" / "example_queries.sql"


def guard(sql):
    return check_and_wrap(sql, ROW_LIMIT, TIMEOUT_MS)


# ---------------------------------------------------------------- 拒绝类


def test_reject_empty():
    for sql in ("", "   ", None):
        r = guard(sql)
        assert not r.ok
        assert "空" in r.error


def test_reject_multi_statement():
    r = guard("SELECT 1; SELECT 2")
    assert not r.ok
    assert "多条" in r.error


def test_allow_trailing_semicolon():
    r = guard("SELECT 1;")
    assert r.ok


def test_reject_non_select_first():
    cases = [
        ("UPDATE fact_orders SET payment_amount=0", "UPDATE"),
        ("DELETE FROM fact_orders", "DELETE"),
        ("DROP TABLE fact_orders", "DROP"),
        ("TRUNCATE TABLE fact_orders", "TRUNCATE"),
        ("SHOW TABLES", "SHOW"),
    ]
    for sql, kw in cases:
        r = guard(sql)
        assert not r.ok, sql
        assert kw in r.error, (sql, r.error)


def test_reject_cte_with_helpful_message():
    r = guard("WITH t AS (SELECT 1) SELECT * FROM t")
    assert not r.ok
    assert "5.7" in r.error
    assert "子查询" in r.error


def test_reject_blacklist_keywords():
    cases = [
        "SELECT * FROM fact_orders INTO OUTFILE '/tmp/x'",
        "SELECT * FROM fact_orders INTO DUMPFILE '/tmp/x'",
        "SELECT SLEEP(30)",
        "SELECT BENCHMARK(100000000, MD5('x'))",
        "SELECT GET_LOCK('a', 100)",
        "SELECT * FROM fact_orders FOR UPDATE",
        "SELECT LOAD_FILE('/etc/passwd')",
    ]
    for sql in cases:
        r = guard(sql)
        assert not r.ok, sql
        assert "被禁止的关键字" in r.error, (sql, r.error)


# ---------------------------------------------------------------- 放行类


def test_allow_keyword_inside_string():
    r = guard("SELECT 'DROP TABLE x' AS s FROM dim_platform")
    assert r.ok, r.error


def test_allow_keyword_inside_comment():
    r = guard("SELECT platform_name FROM dim_platform -- UPDATE later")
    assert r.ok, r.error


def test_allow_replace_function():
    """REPLACE() 是合法函数，不应被黑名单误杀。"""
    r = guard("SELECT REPLACE(platform_name, '淘宝', 'TB') AS name FROM dim_platform")
    assert r.ok, r.error


# ---------------------------------------------------------------- 包装类


def test_wrap_adds_limit_and_hint():
    r = guard("SELECT platform_id FROM dim_platform")
    assert r.ok
    assert r.sql.startswith("SELECT /*+ MAX_EXECUTION_TIME(10000) */ * FROM (")
    assert r.sql.endswith("AS _guard_sub LIMIT 1000")


def test_keep_small_limit_without_relimit():
    r = guard("SELECT product_id FROM dim_product ORDER BY product_id LIMIT 10")
    assert r.ok
    assert r.sql.endswith("AS _guard_sub")
    assert "LIMIT 1000" not in r.sql
    assert "LIMIT 10" in r.sql


def test_over_limit_is_rewrapped():
    """内层 LIMIT 超过行数上限时不可信，外层必须再包一层。"""
    r = guard("SELECT product_id FROM dim_product LIMIT 99999")
    assert r.ok
    assert r.sql.endswith("AS _guard_sub LIMIT 1000")


def test_limit_offset_form_is_trusted():
    r = guard("SELECT product_id FROM dim_product LIMIT 10 OFFSET 5")
    assert r.ok
    assert r.sql.endswith("AS _guard_sub")
    assert "LIMIT 1000" not in r.sql


def test_timeout_and_limit_params_respected():
    r = check_and_wrap("SELECT 1", 500, 3000)
    assert r.ok
    assert "MAX_EXECUTION_TIME(3000)" in r.sql
    assert r.sql.endswith("LIMIT 500")


# ---------------------------------------------------------------- 真实查询回归


def _example_queries():
    text = _FIXTURE.read_text(encoding="utf-8")
    return [p.strip() for p in text.split(";") if "SELECT" in p.upper()]


def test_fixture_has_eight_queries():
    assert len(_example_queries()) == 8


def test_all_example_queries_pass_guard():
    """数据集 8 条真实分析查询（Q1~Q8）必须全部放行且可包装。"""
    for i, sql in enumerate(_example_queries(), 1):
        r = check_and_wrap(sql, ROW_LIMIT, TIMEOUT_MS)
        assert r.ok, f"Q{i} 被误杀: {r.error}\n{sql[:120]}"
        assert r.sql.startswith("SELECT /*+ MAX_EXECUTION_TIME(")
