"""智能问答编排：Agent 推理循环 + 事件流。

流程：历史记忆 → LLM 生成 SQL(流式) → 工具内安全校验+只读执行(失败回喂重试)
→ LLM 生成中文结论(逐 token 推送) → 图表规格 → 助手回答落库。
产出事件：token / chart / done / error。
"""
from __future__ import annotations

import logging
from typing import AsyncGenerator, Dict

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from starlette.concurrency import run_in_threadpool

from app import dao
from app.agent.chart import build_chart_specs
from app.agent.memory import load_history_messages
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.tools import QueryContext, build_tools
from app.config import settings

logger = logging.getLogger(__name__)


def _build_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.LLM_MODEL,
        base_url=settings.LLM_BASE_URL,
        api_key=settings.LLM_API_KEY,
        temperature=settings.LLM_TEMPERATURE,
        timeout=settings.LLM_TIMEOUT,
    )


async def chat_stream(
    user_id: int, session_id: str, question: str
) -> AsyncGenerator[Dict, None]:
    """执行一次问答并以生成器形式产出事件。"""
    if not settings.llm_key_configured:
        yield {
            "event": "error",
            "data": {"msg": "AI 后台尚未配置大模型 API Key，请在 .env 中填写真实的 LLM_API_KEY 后重启服务"},
        }
        return

    # 历史记忆：路由层已把本次提问先落库，这里读最近 MEMORY_TURNS 轮（含当前提问）
    history = await run_in_threadpool(load_history_messages, session_id)
    # 兜底：不经路由的直调场景（如集成测试）历史里没有本次提问，则补上；已有则不重复追加
    if not history or not (
        isinstance(history[-1], HumanMessage) and history[-1].content == question
    ):
        history.append(HumanMessage(content=question))
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + history

    llm = _build_llm()
    ctx = QueryContext()
    tools = build_tools(ctx)
    tool_map = {t.name: t for t in tools}
    llm_with_tools = llm.bind_tools(tools)

    final_answer = ""
    finished = False

    # ---------- Agent 推理循环（工具调用对前端透明） ----------
    for step in range(settings.AGENT_MAX_STEPS):
        aggregated = None
        step_text = ""
        async for chunk in llm_with_tools.astream(messages):
            if chunk.content:
                step_text += chunk.content
                yield {"event": "token", "data": {"text": chunk.content}}
            aggregated = chunk if aggregated is None else aggregated + chunk

        messages.append(aggregated)
        tool_calls = getattr(aggregated, "tool_calls", None) or []

        if not tool_calls:
            # 没有工具调用 = 最终回答（含拒答）
            final_answer = step_text.strip()
            finished = True
            break

        # 执行工具调用（同步的 PyMySQL 调用放到线程池，避免阻塞事件循环）
        for call in tool_calls:
            name = call.get("name", "")
            args = call.get("args", {}) or {}
            tool = tool_map.get(name)
            if tool is None:
                tool_result = f"工具 {name} 不存在"
            else:
                try:
                    tool_result = await run_in_threadpool(tool.invoke, args)
                except Exception as e:  # noqa: BLE001
                    tool_result = f"工具执行异常：{e}"
            messages.append(
                ToolMessage(content=str(tool_result), tool_call_id=call.get("id"), name=name)
            )

    # ---------- 达到步数上限仍未收尾：要求模型直接作答 ----------
    if not finished:
        logger.warning(
            "Agent 达到最大步数 %d，强制收尾，session=%s",
            settings.AGENT_MAX_STEPS,
            session_id,
        )
        messages.append(
            HumanMessage(
                content="请现在直接给出最终回答：若已经拿到数据就输出分析结论；"
                "如果用户请求的是写操作或无关问题，就礼貌拒绝。不要再调用工具。"
            )
        )
        fallback_text = ""
        async for chunk in llm.astream(messages):
            if chunk.content:
                fallback_text += chunk.content
                yield {"event": "token", "data": {"text": chunk.content}}
        final_answer = fallback_text.strip()

    # ---------- 图表规格：LLM 只定形状，数据取真实结果集 ----------
    chart_specs: list = []
    if ctx.executed and ctx.last_result is not None:
        chart_specs = await build_chart_specs(llm, question, ctx.last_result)
        if chart_specs:
            yield {"event": "chart", "data": {"charts": chart_specs}}

    # ---------- 助手回答落库（连同图表规格与最终 SQL），回填 message_id ----------
    executed_sql = (
        ctx.last_result.sql if (ctx.executed and ctx.last_result is not None) else None
    )
    message_id = await run_in_threadpool(
        dao.add_message, session_id, "assistant", final_answer, chart_specs or None, executed_sql
    )

    logger.info(
        "问答完成 user=%s session=%s 执行SQL=%s 失败尝试=%d",
        user_id,
        session_id,
        ctx.executed,
        ctx.failed_attempts,
    )
    yield {
        "event": "done",
        "data": {
            "message_id": int(message_id),
            "executed": ctx.executed,
            "failed_attempts": ctx.failed_attempts,
            # 最终执行的 SQL（评测/导出/调试用；未执行时为 None）
            "sql": executed_sql,
        },
    }
