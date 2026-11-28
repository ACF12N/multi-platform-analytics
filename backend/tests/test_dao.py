"""会话/消息 DAO 测试（使用本地应用库 ai_analysis_* 两张表）。"""
import pytest

from app import dao


@pytest.fixture()
def temp_session():
    data = dao.create_session(user_id=1)
    sid = data["session_id"]
    yield sid
    dao.delete_session(sid, user_id=1)  # 级联清理消息


def test_create_get_list_delete(temp_session):
    row = dao.get_session(temp_session, user_id=1)
    assert row is not None
    assert row["user_id"] == 1
    assert row["title"] == "新会话"

    listed = dao.list_sessions(user_id=1)
    assert any(s["session_id"] == temp_session for s in listed)

    assert dao.delete_session(temp_session, user_id=1) == 1
    assert dao.get_session(temp_session, user_id=1) is None
    # 删除不存在的返回 0
    assert dao.delete_session(temp_session, user_id=1) == 0


def test_delete_requires_owner(temp_session):
    assert dao.delete_session(temp_session, user_id=999) == 0
    assert dao.get_session(temp_session, user_id=1) is not None


def test_add_list_messages_with_chart_spec(temp_session):
    uid = dao.add_message(temp_session, "user", "各平台GMV对比", None)
    specs = [{"type": "bar", "title": "GMV", "data": []}]
    aid = dao.add_message(temp_session, "assistant", "京东最高", specs)
    assert uid > 0 and aid > uid
    assert dao.count_messages(temp_session) == 2

    msgs = dao.list_messages(temp_session)
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert msgs[1]["content"] == "京东最高"
    assert msgs[1]["chart_spec"] == specs  # JSON 往返一致
    assert msgs[0]["chart_spec"] is None


def test_maybe_set_title_only_first_message(temp_session):
    dao.maybe_set_title(temp_session, "第一问" + "x" * 40)
    assert dao.get_session(temp_session, user_id=1)["title"] == "第一问" + "x" * 17  # 共20字
    # 已改标题后不再覆盖
    dao.maybe_set_title(temp_session, "第二问")
    assert dao.get_session(temp_session, user_id=1)["title"] == "第一问" + "x" * 17


def test_recent_text_messages_window(temp_session):
    for i in range(5):
        dao.add_message(temp_session, "user" if i % 2 == 0 else "assistant", f"msg{i}", None)
    rows = dao.recent_text_messages(temp_session, turns=2)
    assert len(rows) == 4  # 2N 条
    assert [r["content"] for r in rows] == ["msg1", "msg2", "msg3", "msg4"]  # 按时间正序
