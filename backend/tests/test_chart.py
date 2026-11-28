"""图表规格生成测试：LLM 定形状、服务端验字段/裁行数/降级。"""
import asyncio

from app.agent.chart import ChartMeta, _enrich, build_chart_specs
from app.agent.dw import QueryResult


def _result(rows, columns=None):
    return QueryResult(
        columns=columns or ["platform_name", "gmv"],
        rows=rows,
        sql="SELECT ...",
    )


def test_enrich_valid_bar():
    r = _result([{"platform_name": "京东", "gmv": 4321890.17}] * 3)
    meta = ChartMeta(type="bar", title="平台GMV", x_field="platform_name", y_fields=["gmv"], y_names=["GMV"])
    spec = _enrich(meta, r)
    assert spec["type"] == "bar"
    assert spec["x_field"] == "platform_name"
    assert spec["y_fields"] == ["gmv"]
    assert spec["y_names"] == ["GMV"]
    assert len(spec["data"]) == 3
    assert spec["data"][0] == {"platform_name": "京东", "gmv": 4321890.17}


def test_enrich_rejects_unknown_columns():
    r = _result([{"platform_name": "淘宝", "gmv": 1}])
    bad_x = ChartMeta(type="bar", title="t", x_field="nope", y_fields=["gmv"], y_names=["g"])
    assert _enrich(bad_x, r) is None
    bad_y = ChartMeta(type="bar", title="t", x_field="platform_name", y_fields=["nope"], y_names=["n"])
    assert _enrich(bad_y, r) is None


def test_enrich_pie_keeps_single_y_and_pads_names():
    r = _result([{"platform_name": "拼多多", "gmv": 1, "orders": 2}])
    meta = ChartMeta(type="pie", title="t", x_field="platform_name", y_fields=["gmv", "orders"], y_names=[])
    spec = _enrich(meta, r)
    assert spec["y_fields"] == ["gmv"]  # 饼图只留一个
    assert spec["y_names"] == ["gmv"]  # 缺名回填字段名


def test_enrich_respects_max_rows():
    r = _result([{"platform_name": f"p{i}", "gmv": i} for i in range(150)])
    meta = ChartMeta(type="bar", title="t", x_field="platform_name", y_fields=["gmv"], y_names=["g"])
    spec = _enrich(meta, r)
    assert len(spec["data"]) == 100  # bar 上限


def test_build_chart_specs_degrades_on_llm_error():
    class BrokenLLM:
        def with_structured_output(self, *a, **k):
            raise RuntimeError("structured output unavailable")

    r = _result([{"platform_name": "京东", "gmv": 1}])
    assert asyncio.run(build_chart_specs(BrokenLLM(), "问题", r)) == []


def test_build_chart_specs_empty_result_skips_llm():
    class ExplodingLLM:
        def with_structured_output(self, *a, **k):
            raise AssertionError("空结果不应调用 LLM")

    empty = QueryResult(columns=[], rows=[], sql="SELECT 1")
    assert asyncio.run(build_chart_specs(ExplodingLLM(), "问题", empty)) == []
