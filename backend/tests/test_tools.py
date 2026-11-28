"""工具层测试（S4）：守卫拦截路径不触库，SQL 执行错误回喂路径走本地库。"""
from app.agent.tools import QueryContext, build_tools


def _sql_tool(ctx):
    return build_tools(ctx)[0]


def test_guard_reject_drop_without_db():
    ctx = QueryContext()
    out = _sql_tool(ctx).invoke({"sql": "DROP TABLE fact_orders"})
    assert "安全校验拒绝" in out
    assert ctx.executed is False
    assert ctx.failed_attempts == 1
    assert ctx.last_result is None


def test_guard_reject_multi_statement():
    ctx = QueryContext()
    out = _sql_tool(ctx).invoke({"sql": "SELECT 1; SELECT 2"})
    assert "安全校验拒绝" in out
    assert ctx.executed is False


def test_guard_reject_cte_with_hint():
    ctx = QueryContext()
    out = _sql_tool(ctx).invoke({"sql": "WITH t AS (SELECT 1) SELECT * FROM t"})
    assert "安全校验拒绝" in out
    assert "子查询" in out  # 5.7 改写提示回喂给模型


def test_sql_error_feeds_back_to_model():
    """字段名不存在：真实执行报错，错误文本回喂，且不产生结果。"""
    ctx = QueryContext()
    out = _sql_tool(ctx).invoke({"sql": "SELECT no_such_column FROM dim_platform"})
    assert "SQL 执行失败" in out
    assert ctx.executed is False
    assert ctx.failed_attempts == 1


def test_successful_query_stores_context():
    ctx = QueryContext()
    out = _sql_tool(ctx).invoke({"sql": "SELECT platform_name FROM dim_platform ORDER BY platform_id"})
    assert out.startswith("| platform_name |")
    assert "淘宝" in out and "抖音" in out
    assert ctx.executed is True
    assert ctx.last_result is not None
    assert len(ctx.last_result.rows) == 4
