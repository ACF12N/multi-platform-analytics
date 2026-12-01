"""冒烟3题: few-shot型/最高型(验LIMIT1)/修复标签型(验中文枚举)."""
import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

EVAL = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL))
import run_eval as R  # noqa: E402

items = json.loads((EVAL / "eval_set.json").read_text(encoding="utf-8"))["items"]
picks = [
    next(it for it in items if it["family"] == "平台"),      # few-shot 型
    next(it for it in items if "GMV最高" in it["question"]),  # 验 LIMIT 1
    next(it for it in items if "会员等级的客户数" in it["question"]),  # 验中文枚举
]

cache = {}
for it in picks:
    rec = R.attempt_run(it, cache)
    sql = (rec.get("sql") or "").replace("\n", " ")[:150]
    print(f"{it['id']} [{it['question'][:16]}] "
          f"strict={rec['strict']} lenient={rec['lenient']} "
          f"coverage={rec.get('coverage')} lat={rec['latency_ms']}ms "
          f"rows={rec['model_n']}/{rec['gold_n']}")
    print(f"   sql: {sql}")
