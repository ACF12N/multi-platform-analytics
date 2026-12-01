"""会话/消息数据访问层（应用库 ai_analysis_* 两张表）。"""
import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import text

from app.database import app_session

TITLE_MAX_LEN = 20


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def create_session(user_id: int) -> Dict[str, Any]:
    session_id = str(uuid.uuid4())
    now = _now_str()
    with app_session() as db:
        db.execute(
            text(
                "INSERT INTO ai_analysis_session (session_id, user_id, title, created_at, updated_at) "
                "VALUES (:sid, :uid, :title, :ts, :ts)"
            ),
            {"sid": session_id, "uid": user_id, "title": "新会话", "ts": now},
        )
    return {"session_id": session_id, "title": "新会话", "created_at": now}


def list_sessions(user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
    sql = text(
        """
        SELECT s.session_id, s.title, s.updated_at,
               COUNT(m.message_id) AS msg_count
          FROM ai_analysis_session s
          LEFT JOIN ai_analysis_message m ON m.session_id = s.session_id
         WHERE s.user_id = :uid
         GROUP BY s.session_id, s.title, s.updated_at
         ORDER BY s.updated_at DESC
         LIMIT :lim
        """
    )
    with app_session() as db:
        rows = db.execute(sql, {"uid": user_id, "lim": limit}).mappings().all()
    result = []
    for r in rows:
        updated = r["updated_at"]
        result.append(
            {
                "session_id": r["session_id"],
                "title": r["title"],
                "msg_count": int(r["msg_count"] or 0),
                "updated_at": updated.strftime("%Y-%m-%d") if isinstance(updated, datetime) else str(updated),
            }
        )
    return result


def get_session(session_id: str, user_id: int) -> Optional[Dict[str, Any]]:
    with app_session() as db:
        row = db.execute(
            text(
                "SELECT session_id, user_id, title, created_at, updated_at "
                "FROM ai_analysis_session WHERE session_id = :sid"
            ),
            {"sid": session_id},
        ).mappings().first()
    if row is None:
        return None
    return {
        "session_id": row["session_id"],
        "user_id": int(row["user_id"]),
        "title": row["title"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def delete_session(session_id: str, user_id: int) -> int:
    """删除会话（消息由 ON DELETE CASCADE 级联删除）。返回删除行数。"""
    with app_session() as db:
        cursor = db.execute(
            text("DELETE FROM ai_analysis_session WHERE session_id = :sid AND user_id = :uid"),
            {"sid": session_id, "uid": user_id},
        )
        return cursor.rowcount


def count_messages(session_id: str) -> int:
    with app_session() as db:
        row = db.execute(
            text("SELECT COUNT(*) AS c FROM ai_analysis_message WHERE session_id = :sid"),
            {"sid": session_id},
        ).mappings().first()
    return int(row["c"])


def add_message(
    session_id: str,
    role: str,
    content: str,
    chart_spec: Optional[List[Dict]] = None,
    sql_text: Optional[str] = None,
) -> int:
    """写入一条消息，返回 message_id。sql_text 记录最终执行的 SQL（报表导出用）。"""
    spec_json = json.dumps(chart_spec, ensure_ascii=False) if chart_spec else None
    now = _now_str()
    with app_session() as db:
        result = db.execute(
            text(
                "INSERT INTO ai_analysis_message (session_id, role, content, chart_spec, sql_text, created_at) "
                "VALUES (:sid, :role, :content, :spec, :sql, :ts)"
            ),
            {
                "sid": session_id,
                "role": role,
                "content": content,
                "spec": spec_json,
                "sql": sql_text,
                "ts": now,
            },
        )
        message_id = result.lastrowid
        # 刷新会话最近活跃时间
        db.execute(
            text("UPDATE ai_analysis_session SET updated_at = :ts WHERE session_id = :sid"),
            {"sid": session_id, "ts": now},
        )
    return int(message_id)


def maybe_set_title(session_id: str, question: str) -> None:
    """会话首条用户消息时，用问题前 20 字作为标题。"""
    title = question.strip().replace("\n", " ")[:TITLE_MAX_LEN]
    with app_session() as db:
        db.execute(
            text(
                "UPDATE ai_analysis_session SET title = :title "
                "WHERE session_id = :sid AND title = '新会话'"
            ),
            {"title": title, "sid": session_id},
        )


def list_messages(session_id: str) -> List[Dict[str, Any]]:
    with app_session() as db:
        rows = db.execute(
            text(
                "SELECT message_id, role, content, chart_spec, sql_text, created_at "
                "FROM ai_analysis_message WHERE session_id = :sid ORDER BY message_id ASC"
            ),
            {"sid": session_id},
        ).mappings().all()
    result = []
    for r in rows:
        spec = r["chart_spec"]
        if isinstance(spec, str):
            try:
                spec = json.loads(spec)
            except (TypeError, ValueError):
                spec = None
        created = r["created_at"]
        result.append(
            {
                "message_id": int(r["message_id"]),
                "role": r["role"],
                "content": r["content"],
                "chart_spec": spec,
                "sql": r["sql_text"],
                "created_at": created.strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(created, datetime)
                else str(created),
            }
        )
    return result


def recent_text_messages(session_id: str, turns: int) -> List[Dict[str, str]]:
    """取最近 N 轮（2N 条）用于多轮记忆。"""
    with app_session() as db:
        rows = db.execute(
            text(
                """
                SELECT role, content FROM (
                    SELECT message_id, role, content
                      FROM ai_analysis_message
                     WHERE session_id = :sid
                     ORDER BY message_id DESC
                     LIMIT :lim
                ) t ORDER BY message_id ASC
                """
            ),
            {"sid": session_id, "lim": turns * 2},
        ).mappings().all()
    return [{"role": r["role"], "content": r["content"]} for r in rows]
