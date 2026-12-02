"""OpenAI 兼容对外接口测试（LLM 用桩替换，不打真实 API）。"""
import re

from fastapi.testclient import TestClient

from app import dao
from app.agent import service
from app.config import settings
from app.main import app

client = TestClient(app)


async def _fake_stream(user_id, session_id, question):
    yield {"event": "token", "data": {"text": "四平台GMV：京东最高。"}}
    yield {
        "event": "chart",
        "data": {
            "charts": [
                {
                    "type": "bar",
                    "title": "GMV",
                    "x_field": "platform",
                    "y_fields": ["gmv"],
                    "y_names": ["GMV"],
                    "data": [{"platform": "京东", "gmv": 1}],
                }
            ]
        },
    }
    yield {
        "event": "done",
        "data": {"message_id": 1, "executed": True, "failed_attempts": 0, "sql": "SELECT 1"},
    }


def _body(q="各平台GMV对比", stream=False):
    return {"model": "any", "messages": [{"role": "user", "content": q}], "stream": stream}


def test_models_shape(monkeypatch):
    monkeypatch.setattr(service, "chat_stream", _fake_stream)
    r = client.get("/v1/models")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["object"] == "list"
    assert d["data"][0]["id"] == settings.LLM_MODEL


def test_completion_non_stream(monkeypatch):
    monkeypatch.setattr(service, "chat_stream", _fake_stream)
    r = client.post("/v1/chat/completions", json=_body())
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["object"] == "chat.completion"
    assert d["model"] == settings.LLM_MODEL
    assert d["choices"][0]["message"]["role"] == "assistant"
    assert "京东最高" in d["choices"][0]["message"]["content"]
    assert d["choices"][0]["finish_reason"] == "stop"
    assert d["usage"]["total_tokens"] > 0
    assert len(d["charts"]) == 1
    assert d["sql"] == "SELECT 1"
    # 每次调用新建会话并落库（前端 UI 可回看），测完删除
    sid = d["session_id"]
    assert dao.get_session(sid, 1) is not None
    assert dao.delete_session(sid, 1) == 1


def test_completion_stream(monkeypatch):
    monkeypatch.setattr(service, "chat_stream", _fake_stream)
    r = client.post("/v1/chat/completions", json=_body(stream=True))
    assert r.status_code == 200, r.text
    text = r.text
    assert "chat.completion.chunk" in text
    assert '"finish_reason": "stop"' in text
    assert "data: [DONE]" in text
    assert "\n\n" in text, "SSE 帧必须以真实空行分隔"
    assert "\\n\\n" not in text, "不能出现字面量 \\n（转义写错会导致客户端解析失败）"
    m = re.search(r'"session_id": "([0-9a-f-]+)"', text)
    assert m, "流式末块应带 session_id 便于审计"
    assert dao.delete_session(m.group(1), 1) == 1


def test_auth_optional_key(monkeypatch):
    monkeypatch.setattr(service, "chat_stream", _fake_stream)
    monkeypatch.setattr(settings, "OPENAPI_KEY", "sekret-123")
    r = client.post("/v1/chat/completions", json=_body())
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "invalid_api_key"
    r = client.post(
        "/v1/chat/completions", json=_body(), headers={"Authorization": "Bearer nope"}
    )
    assert r.status_code == 401
    r = client.post(
        "/v1/chat/completions", json=_body(), headers={"Authorization": "Bearer sekret-123"}
    )
    assert r.status_code == 200, r.text
    assert dao.delete_session(r.json()["session_id"], 1) == 1
    # /v1/models 同样受保护
    assert client.get("/v1/models").status_code == 401


def test_validation_errors(monkeypatch):
    monkeypatch.setattr(service, "chat_stream", _fake_stream)
    r = client.post("/v1/chat/completions", json={"messages": [{"role": "assistant", "content": "hi"}]})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_messages"
    r = client.post("/v1/chat/completions", json={"messages": []})
    assert r.status_code == 400
    r = client.post("/v1/chat/completions", json=_body("啊" * 501))
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "question_too_long"
