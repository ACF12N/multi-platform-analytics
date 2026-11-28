"""多轮记忆加载测试。"""
from langchain_core.messages import AIMessage, HumanMessage

from app import dao
from app.agent.memory import load_history_messages


def test_load_history_builds_langchain_messages():
    data = dao.create_session(user_id=1)
    sid = data["session_id"]
    try:
        dao.add_message(sid, "user", "问题一", None)
        dao.add_message(sid, "assistant", "回答一", None)
        msgs = load_history_messages(sid)
        assert len(msgs) == 2
        assert isinstance(msgs[0], HumanMessage) and msgs[0].content == "问题一"
        assert isinstance(msgs[1], AIMessage) and msgs[1].content == "回答一"
    finally:
        dao.delete_session(sid, user_id=1)


def test_load_history_empty_session():
    data = dao.create_session(user_id=1)
    sid = data["session_id"]
    try:
        assert load_history_messages(sid) == []
    finally:
        dao.delete_session(sid, user_id=1)
