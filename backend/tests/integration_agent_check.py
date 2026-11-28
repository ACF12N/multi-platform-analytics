"""S4 端到端验证（手动运行，不进 pytest）：

真实 LLM + Agent 循环 + 守卫 + 只读数仓，一问一答，
断言 token 流产出、SQL 真实执行、done 事件携带 executed=True。

运行： cd backend && ./.venv/Scripts/python.exe tests/integration_agent_check.py
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agent.service import chat_stream


async def main():
    question = "四个平台里哪个GMV最高？顺便对比一下各平台的退款率"
    events = []
    async for ev in chat_stream(user_id=1, session_id="s4-check", question=question):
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
    print(f"\nAGENT_E2E_PASS tokens={kinds.count('token')} failed_attempts={done['data']['failed_attempts']}")


if __name__ == "__main__":
    asyncio.run(main())
