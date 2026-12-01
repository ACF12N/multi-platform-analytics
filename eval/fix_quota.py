"""配额修正: 平台-2(与综合族重复) 商品-2(Top20/覆盖订单数) 时间+3, 修EXPECT键."""
import re
from pathlib import Path

BASE = Path(r"E:\毕业论文材料\multi-platform-analytics\eval")


def drop(src: str, question: str) -> str:
    pat = re.compile(r'    add\("[^"]*", "[^"]*", "' + re.escape(question)
                     + r'", """[\s\S]*?"""\)\n')
    hits = pat.findall(src)
    assert len(hits) == 1, f"{question}: 命中{len(hits)}次"
    return pat.sub("", src, count=1)


# 1) 平台族删2 (综合族"退款率最高和最低的平台分别是谁"已覆盖)
p = BASE / "qfam_platform_time.py"
src = p.read_text(encoding="utf-8")
src = drop(src, "哪个平台的退款率最低")
src = drop(src, "哪个平台的退款率最高")

# 时间族补3 (追加到文件末尾=register末尾)
NEW_TIME = '''
    add("时间", "易", "2025年上半年的GMV是多少", """
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)
   AND order_date >= '2025-01-01' AND order_date < '2025-07-01'""")
    add("时间", "中", "订单量最多的10天是哪些", """
SELECT DATE(order_date) AS order_day, COUNT(DISTINCT order_id) AS order_cnt
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)
 GROUP BY DATE(order_date)
 ORDER BY order_cnt DESC
 LIMIT 10""")
    add("时间", "易", "2026年3月的GMV是多少", """
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)
   AND order_date >= '2026-03-01' AND order_date < '2026-04-01'""")
'''
src = src.rstrip("\n") + "\n" + NEW_TIME
p.write_text(src, encoding="utf-8")

# 2) 商品族删2 (Top20与Top5/Top10重复; 覆盖订单数与类目销量重复)
p = BASE / "qfam_product_store.py"
src = p.read_text(encoding="utf-8")
src = drop(src, "销售额Top20的商品")
src = drop(src, "各一级类目覆盖的订单数")
p.write_text(src, encoding="utf-8")

# 3) generate.py EXPECT 键名对齐实际族名
p = BASE / "generate.py"
src = p.read_text(encoding="utf-8")
old = 'EXPECT = {"平台对比": 40, "时间趋势": 40, "商品类目": 40,\n          "店铺结算": 30, "客户画像": 20, "综合": 30}'
new = 'EXPECT = {"平台": 40, "时间": 40, "商品类目": 40,\n          "店铺结算": 30, "客户画像": 20, "综合": 30}'
assert old in src, "EXPECT块未找到"
src = src.replace(old, new, 1)
p.write_text(src, encoding="utf-8")

print("FIXED: 平台-2 时间+3 商品-2 EXPECT键已改")
