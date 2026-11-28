"""S5 端到端验证（手动运行，不进 pytest）：

真实 LLM + Agent 循环 + 守卫 + 只读数仓 + 落库，走与路由层一致的流程
（先落用户消息，再流式问答），断言 token/chart/done 事件与数据库回读。

运行： cd backend && ./.venv/Scripts/python.exe tests/integration_agent_check.py
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import dao
from app.agent.service import chat_stream

SESSION_ID = "s5-e2e"


def _reset_session():
    existing = dao.get_session(SESSION_ID, user_id=1)
    if existing is not None:
        dao.delete_session(SESSION_ID, user_id=1)
    from sqlalchemy import text

    from app.database import app_session

    with app_session() as db:
        db.execute(
            text(
                "INSERT INTO ai_analysis_session (session_id, user_id, title, created_at, updated_at) "
                "VALUES (:sid, 1, 'S5验证', NOW(), NOW())"
            ),
            {"sid": SESSION_ID},
        )


async def main():
    _reset_session()
    question = "抖音的直播时段分布有什么特点？"
    # 与路由层一致：用户消息先落库
    dao.add_message(SESSION_ID, "user", question, None)

    events = []
    async for ev in chat_stream(user_id=1, session_id=SESSION_ID, question=question):
        events.append(ev)
        if ev["event"] == "token":
            print(ev["data"]["text"], end="", flush=True)
        else:
            print(f"\n[{ev['event']}] {ev['data']}")

    kinds = [e["event"] for e in events]
    assert "done" in kinds, f"缺少 done 事件: {kinds}"
    assert "token" in kinds, "没有产出任何 token"
    done = next(e for e in events if e["event"] == "done")
    assert done["data"]["executed"] is True, f"未执行任何 SQL: {done}"
    assert isinstance(done["data"]["message_id"], int), "done 未回填 message_id"

    # 数据库回读：assistant 消息已落库，且内容非空
    msgs = dao.list_messages(SESSION_ID)
    roles = [m["role"] for m in msgs]
    assert roles == ["user", "assistant"], roles
    assert msgs[1]["content"].strip(), "assistant 回答为空"
    print(f"\nmessages={len(msgs)} chart_spec={'有' if msgs[1]['chart_spec'] else '无'}")
    print(
        f"AGENT_E2E_PASS tokens={kinds.count('token')} "
        f"charts={kinds.count('chart')} message_id={done['data']['message_id']}"
    )


if __name__ == "__main__":
    asyncio.run(main())
