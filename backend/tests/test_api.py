"""HTTP 接口测试（TestClient，不触发真实 LLM 调用）。"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["code"] == 0


def test_meta_reports_model():
    r = client.get("/meta")
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == 0
    assert body["data"]["model"]
    assert body["data"]["base_url"].startswith("http")


def test_suggestions():
    r = client.get("/suggestions")
    assert r.status_code == 200
    data = r.json()["data"]
    assert isinstance(data, list) and 4 <= len(data) <= 6
    assert all(isinstance(s, str) and s for s in data)


def test_session_lifecycle():
    # 创建
    r = client.post("/sessions")
    assert r.status_code == 200
    sid = r.json()["data"]["session_id"]

    # 列表包含新会话
    r = client.get("/sessions")
    assert any(s["session_id"] == sid for s in r.json()["data"])

    # 空历史
    r = client.get(f"/sessions/{sid}/messages")
    assert r.json()["data"] == []

    # 删除
    r = client.delete(f"/sessions/{sid}")
    assert r.json()["code"] == 0
    # 再删 404（统一错误格式）
    r = client.delete(f"/sessions/{sid}")
    assert r.status_code == 404
    assert r.json() == {"code": 404, "msg": "会话不存在或无权删除"}


def test_chat_rejects_empty_question():
    r = client.post("/sessions/no-such/chat", json={"question": "  "})
    assert r.status_code == 400
    assert r.json()["msg"] == "问题不能为空"


def test_chat_rejects_nonexistent_session():
    r = client.post("/sessions/no-such/chat", json={"question": "各平台GMV对比"})
    assert r.status_code == 404
    assert r.json() == {"code": 404, "msg": "会话不存在"}


def test_messages_404_shape():
    r = client.get("/sessions/no-such/messages")
    assert r.status_code == 404
    assert r.json() == {"code": 404, "msg": "会话不存在"}


def test_sse_frame_format():
    """SSE 帧必须是真实换行（历史 bug：\\n 字面量导致前端解析失败）。"""
    from app.routers.chat import _sse

    frame = _sse("token", {"text": "你好"})
    assert frame == 'event: token\ndata: {"text": "你好"}\n\n'
    assert "\\n" not in frame  # 不允许字面反斜杠n
