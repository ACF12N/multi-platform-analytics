"""智能问答接口（SSE 流式）。"""
import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from starlette.concurrency import run_in_threadpool
from starlette.responses import StreamingResponse

from app import dao
from app.agent import service
from app.deps import get_current_user_id
from app.schemas import ChatRequest

logger = logging.getLogger(__name__)
router = APIRouter(tags=["智能问答"])

_SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",  # 禁用 Nginx 缓冲，保证流式实时下发
}


def _sse(event: str, data: dict) -> str:
    # 注意：必须是真实换行，事件块以空行结尾
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/sessions/{session_id}/chat", summary="智能问答(SSE流式)")
async def chat(
    session_id: str,
    body: ChatRequest,
    user_id: int = Depends(get_current_user_id),
):
    try:
        question = body.validated_question()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # 会话归属校验（越权/不存在直接 4xx，不进入流式）
    session = await run_in_threadpool(dao.get_session, session_id, user_id)
    if session is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    if session["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="无权访问该会话")

    # 用户消息先落库；首条消息顺带生成会话标题
    await run_in_threadpool(dao.add_message, session_id, "user", question, None)
    await run_in_threadpool(dao.maybe_set_title, session_id, question)

    async def event_generator():
        try:
            async for event in service.chat_stream(user_id, session_id, question):
                yield _sse(event["event"], event["data"])
        except Exception as e:  # noqa: BLE001
            logger.exception("问答流程异常 session=%s", session_id)
            yield _sse("error", {"msg": f"AI 服务暂时不可用，请稍后重试（{type(e).__name__}）"})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers=_SSE_HEADERS,
    )
