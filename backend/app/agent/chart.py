"""图表规格生成：LLM 决定图表"形状"，服务端填充真实数据。

- LLM 只输出 type/title/x_field/y_fields/y_names（结构化输出，避免数字幻觉）；
- data 由服务端直接用 SQL 结果集填充，并按图表类型裁剪行数。
"""
import logging
from typing import List, Literal, Optional

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field

from app.agent.dw import QueryResult
from app.agent.prompts import CHART_PROMPT

logger = logging.getLogger(__name__)

# 各类型图表最多下发的数据行数
_MAX_ROWS = {"bar": 100, "line": 400, "pie": 50, "table": 50}


class ChartMeta(BaseModel):
    type: Literal["bar", "line", "pie", "table"] = Field(description="图表类型")
    title: str = Field(description="中文图表标题")
    x_field: str = Field(description="作为类目轴/标签的字段名")
    y_fields: List[str] = Field(description="数值字段名数组")
    y_names: List[str] = Field(description="数值字段中文展示名，与 y_fields 一一对应")


class ChartMetaList(BaseModel):
    charts: List[ChartMeta] = Field(default_factory=list)


async def build_chart_specs(llm: BaseChatModel, question: str, result: QueryResult) -> List[dict]:
    """生成 chart_spec 数组；任何异常都降级为无图表（不影响文字回答）。"""
    if not result.columns or not result.rows:
        return []
    try:
        structured_llm = llm.with_structured_output(ChartMetaList, method="function_calling")
        sample = [
            {col: result.rows[i].get(col) for col in result.columns}
            for i in range(min(5, len(result.rows)))
        ]
        meta_list: ChartMetaList = await structured_llm.ainvoke(
            CHART_PROMPT.format(
                question=question,
                columns=", ".join(result.columns),
                sample_rows=sample,
            )
        )
    except Exception as e:  # noqa: BLE001
        logger.warning("图表规格生成失败，降级为纯文字：%s", e)
        return []

    specs: List[dict] = []
    for meta in meta_list.charts:
        spec = _enrich(meta, result)
        if spec is not None:
            specs.append(spec)
    return specs


def _enrich(meta: ChartMeta, result: QueryResult) -> Optional[dict]:
    columns = set(result.columns)
    if meta.x_field not in columns:
        return None
    y_fields = [f for f in meta.y_fields if f in columns]
    if not y_fields:
        return None
    # 饼图只允许一个数值字段
    if meta.type == "pie":
        y_fields = y_fields[:1]
    y_names = meta.y_names[: len(y_fields)]
    while len(y_names) < len(y_fields):
        y_names.append(y_fields[len(y_names)])

    keep_fields = [meta.x_field] + y_fields
    limit = _MAX_ROWS.get(meta.type, 100)
    data = [{f: row.get(f) for f in keep_fields} for row in result.rows[:limit]]

    return {
        "type": meta.type,
        "title": meta.title or "数据分析图表",
        "x_field": meta.x_field,
        "y_fields": y_fields,
        "y_names": y_names,
        "data": data,
    }
