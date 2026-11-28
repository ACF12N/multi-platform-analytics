"""会话管理接口：创建 / 列表 / 删除 / 历史消息 / 推荐问题。"""
from fastapi import APIRouter, Depends, HTTPException, Query

from app import dao
from app.config import settings
from app.deps import get_current_user_id

router = APIRouter(tags=["会话管理"])


@router.post("/sessions", summary="创建会话")
def create_session(user_id: int = Depends(get_current_user_id)):
    data = dao.create_session(user_id)
    return {"code": 0, "msg": "操作成功", "data": data}


@router.get("/sessions", summary="会话列表")
def list_sessions(
    limit: int = Query(default=50, ge=1, le=200),
    user_id: int = Depends(get_current_user_id),
):
    return {"code": 0, "msg": "操作成功", "data": dao.list_sessions(user_id, limit)}


@router.delete("/sessions/{session_id}", summary="删除会话")
def delete_session(session_id: str, user_id: int = Depends(get_current_user_id)):
    rowcount = dao.delete_session(session_id, user_id)
    if rowcount == 0:
        raise HTTPException(status_code=404, detail="会话不存在或无权删除")
    return {"code": 0, "msg": "删除成功"}


@router.get("/sessions/{session_id}/messages", summary="历史消息")
def list_messages(session_id: str, user_id: int = Depends(get_current_user_id)):
    session = dao.get_session(session_id, user_id)
    if session is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    if session["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="无权访问该会话")
    return {"code": 0, "msg": "操作成功", "data": dao.list_messages(session_id)}


@router.get("/suggestions", summary="推荐问题")
def suggestions(user_id: int = Depends(get_current_user_id)):
    return {"code": 0, "msg": "操作成功", "data": settings.SUGGESTIONS}
