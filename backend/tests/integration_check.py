"""S3 集成验证（手动运行，不进 pytest）：

把数据集 8 条真实分析查询 Q1~Q8 经守卫包装后，在 MySQL 5.7 上实际执行，
验证 MAX_EXECUTION_TIME Hint、包子查询、中文别名、内层 LIMIT 都能被服务器接受。

运行： cd backend && ./.venv/Scripts/python.exe tests/integration_check.py
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, text

from app.agent.guard import check_and_wrap

FIXTURE = Path(__file__).parent / "fixtures" / "example_queries.sql"
ROW_LIMIT = 1000
TIMEOUT_MS = 10000


def dw_url():
    env = Path(__file__).resolve().parents[1] / ".env"
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("DW_DB_URL="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("DW_DB_URL not found in .env")


def example_queries():
    raw = FIXTURE.read_text(encoding="utf-8")
    return [p.strip() for p in raw.split(";") if "SELECT" in p.upper()]


def main():
    engine = create_engine(dw_url(), pool_pre_ping=True)
    passed = 0
    for i, sql in enumerate(example_queries(), 1):
        r = check_and_wrap(sql, ROW_LIMIT, TIMEOUT_MS)
        if not r.ok:
            print(f"Q{i} 守卫拒绝: {r.error}")
            sys.exit(1)
        with engine.connect() as conn:
            rows = conn.execute(text(r.sql)).fetchall()
        cols = rows[0]._mapping.keys() if rows else []
        print(f"Q{i}: OK, {len(rows)} rows, cols={list(cols)[:4]}...")
        passed += 1
    print(f"INTEGRATION_PASS {passed}/8")


if __name__ == "__main__":
    main()
