"""列出三族全部问题(按族分组编号), 用于配额调整."""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qfam_customer_mixed as fam_c
import qfam_platform_time as fam_a
import qfam_product_store as fam_b

groups = defaultdict(list)


def add(family, difficulty, question, sql):
    groups[family].append((difficulty, question))


fam_a.register(add)
fam_b.register(add)
fam_c.register(add)

out = Path(__file__).resolve().parent / "_questions.txt"
lines = []
for fam in ("平台", "时间", "商品类目", "店铺结算", "客户画像", "综合"):
    lines.append(f"== {fam} ({len(groups[fam])}) ==")
    for i, (d, q) in enumerate(groups[fam], 1):
        lines.append(f"  {i:02d} [{d}] {q}")
    lines.append("")
out.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", out, "total", sum(len(v) for v in groups.values()))
