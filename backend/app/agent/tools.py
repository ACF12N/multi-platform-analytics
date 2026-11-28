"""注册给 LangChain 智能体调用的工具。

每次问答创建一个 QueryContext，工具把最近一次成功查询的结果集保存在
context 中，供后续图表规格生成使用（避免让大模型在回复里重复携带数据）。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from langchain_core.tools import BaseTool, tool

from app.agent.dw import QueryResult, run_select, to_markdown_table


@dataclass
class QueryContext:
    """单次问答内工具执行结果的上下文。"""

    last_result: Optional[QueryResult] = None
    executed: bool = False
    failed_attempts: int = 0
    logs: List[str] = field(default_factory=list)


def build_tools(ctx: QueryContext) -> List[BaseTool]:
    """构造绑定本次问答上下文的工具列表。"""

    @tool("sql_query")
    def sql_query(sql: str) -> str:
        """在多平台电商数据仓库上执行一条只读 SELECT 查询，返回 Markdown 表格结果。
        参数 sql 必须是单条 MySQL 5.7 SELECT 语句（不支持 WITH/CTE 与窗口函数）。
        仅允许查询，禁止任何写操作。
        """
        try:
            result = run_select(sql)
        except PermissionError as e:
            # 安全守卫拦截：不消耗重试容错（但仍计数防止死循环）
            ctx.failed_attempts += 1
            ctx.logs.append(f"[守卫拦截] {e}")
            return f"SQL 被安全校验拒绝：{e}。请确保只生成单条 SELECT 查询，不要尝试任何写操作。"
        except Exception as e:  # noqa: BLE001 - SQL 执行错误回喂给大模型修正
            ctx.failed_attempts += 1
            ctx.logs.append(f"[SQL执行失败] {e}")
            return (
                f"SQL 执行失败，数据库返回错误：{e}。"
                "请检查表名、字段名和关联关系后重新生成 SQL（仍只能是 SELECT）。"
            )

        ctx.last_result = result
        ctx.executed = True
        ctx.logs.append(f"[SQL执行成功] 返回{len(result.rows)}行")
        return to_markdown_table(result, max_rows=50)

    return [sql_query]
