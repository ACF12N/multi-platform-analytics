"""S5 HTTP 全链路验证（手动运行，不进 pytest）：

创建会话 → POST SSE 问答（真实 LLM）→ 解析事件流 → 回读历史消息接口。

运行： cd backend && ./.venv/Scripts/python.exe tests/integration_http_check.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def main():
    # 1. 创建会话
    sid = client.post("/sessions").json()["data"]["session_id"]
    print(f"session={sid}")

    # 2. SSE 问答（TestClient 会缓冲完整响应）
    question = "淘宝和京东哪个客单价更高？"
    r = client.post(f"/sessions/{sid}/chat", json={"question": question})
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/event-stream")

    # 3. 解析事件流
    events = []
    for block in r.text.split("\n\n"):
        block = block.strip("\n")
        if not block:
            continue
        ev = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)
        events.append((ev.get("event"), json.loads(ev.get("data", "{}"))))
    kinds = [k for k, _ in events]
    print(f"events={kinds}")
    assert "token" in kinds and "done" in kinds, kinds
    done = dict(events)["done"]
    assert done["executed"] is True
    assert isinstance(done["message_id"], int)

    # 4. 会话列表带标题（首问前20字）+ 历史消息回读
    sessions = client.get("/sessions").json()["data"]
    row = next(s for s in sessions if s["session_id"] == sid)
    print(f"title={row['title']!r} msg_count={row['msg_count']}")
    assert row["title"] == question[:20]
    assert row["msg_count"] >= 2

    msgs = client.get(f"/sessions/{sid}/messages").json()["data"]
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    text_len = sum(len(k and str(d.get("text", ""))) for k, d in events if k == "token")
    assert msgs[1]["content"], "assistant 内容为空"
    print(f"assistant_chars={len(msgs[1]['content'])} streamed_chars={text_len} chart={'有' if msgs[1]['chart_spec'] else '无'}")

    # 5. 清理
    client.delete(f"/sessions/{sid}")
    print("HTTP_E2E_PASS")


if __name__ == "__main__":
    main()
