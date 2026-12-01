"""修复 fix_eval_sources.py 因组号错误造成的 14 处破损块。

破损结构: add 开头三引号 + NEW_SQL + OLD_SQL + 无收尾 + 下一个 add
修复: 定位 add 开头 → 取 body → 按已知 new_sql 拆出 old → 重建 add 语句(SQL 收尾三引号与括号补回)
"""
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

EVAL = Path(__file__).resolve().parent

# 与 fix_eval_sources.py 的 FIXES 完全一致（f=文件, q=原题面, nq=新题面, nsql=新SQL或None）
FIXES = [
    dict(f="qfam_platform_time.py", q="各平台的核心下单时段",
         nq="各平台配置的核心下单时段", nsql=None),
    dict(f="qfam_platform_time.py", q="每月的结算净额趋势",
         nq="按计划结算日期统计每月结算净额趋势", nsql=None),
    dict(f="qfam_platform_time.py", q="每月的平台佣金趋势",
         nq="按计划结算日期统计每月平台佣金趋势", nsql=None),
    dict(f="qfam_product_store.py", q="售价100元以下、100-500元、500元以上各有多少商品",
         nq=None, nsql="""
SELECT CASE WHEN unit_price < 100 THEN '100元以下'
            WHEN unit_price <= 500 THEN '100-500元'
            ELSE '500元以上' END AS price_band,
       COUNT(*) AS product_cnt
  FROM dim_product
 GROUP BY price_band
 ORDER BY product_cnt DESC"""),
    dict(f="qfam_product_store.py", q="各店铺类型的GMV（自营/旗舰/专营）",
         nq=None, nsql="""
SELECT CASE s.store_type WHEN 1 THEN '自营店' WHEN 2 THEN '旗舰店' WHEN 3 THEN '专营店' END AS store_type_name,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_store s ON s.store_id = o.store_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY s.store_type
 ORDER BY gmv DESC"""),
    dict(f="qfam_product_store.py", q="各类型店铺分别有多少家",
         nq=None, nsql="""
SELECT CASE store_type WHEN 1 THEN '自营店' WHEN 2 THEN '旗舰店' WHEN 3 THEN '专营店' END AS store_type_name,
       COUNT(*) AS store_cnt
  FROM dim_store
 GROUP BY store_type
 ORDER BY store_cnt DESC"""),
    dict(f="qfam_customer_mixed.py", q="各会员等级的客户数",
         nq=None, nsql="""
SELECT CASE member_level WHEN 0 THEN '普通会员' WHEN 1 THEN '青铜会员' WHEN 2 THEN '白银会员'
            WHEN 3 THEN '黄金会员' WHEN 4 THEN '钻石会员' END AS member_level_name,
       COUNT(*) AS customer_cnt
  FROM dim_customer
 GROUP BY member_level
 ORDER BY member_level ASC"""),
    dict(f="qfam_customer_mixed.py", q="男性和女性客户的订单量各是多少",
         nq=None, nsql="""
SELECT CASE c.gender WHEN 1 THEN '男' WHEN 2 THEN '女' END AS gender_name,
       COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5) AND c.gender IN (1, 2)
 GROUP BY c.gender
 ORDER BY c.gender ASC"""),
    dict(f="qfam_customer_mixed.py", q="女性客户订单量占比（百分比）",
         nq=None, nsql="""
SELECT ROUND(100 * COUNT(DISTINCT CASE WHEN c.gender = 2 THEN o.order_id END) /
             NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS female_pct
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5)"""),
    dict(f="qfam_customer_mixed.py", q="男性和女性客户的销售额各是多少",
         nq=None, nsql="""
SELECT CASE c.gender WHEN 1 THEN '男' WHEN 2 THEN '女' END AS gender_name,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5) AND c.gender IN (1, 2)
 GROUP BY c.gender
 ORDER BY c.gender ASC"""),
    dict(f="qfam_customer_mixed.py", q="各年龄段（25岁以下、25-34、35-44、45岁及以上）的客户数",
         nq="各年龄段（25岁以下、25-34岁、35-44岁、45岁及以上）的客户数",
         nsql="""
SELECT CASE WHEN age < 25 THEN '25岁以下'
            WHEN age < 35 THEN '25-34岁'
            WHEN age < 45 THEN '35-44岁'
            ELSE '45岁及以上' END AS age_band,
       COUNT(*) AS customer_cnt
  FROM dim_customer
 GROUP BY age_band
 ORDER BY age_band ASC"""),
    dict(f="qfam_customer_mixed.py", q="各年龄段客户的销售额",
         nq="各年龄段（25岁以下、25-34岁、35-44岁、45岁及以上）客户的销售额",
         nsql="""
SELECT CASE WHEN c.age < 25 THEN '25岁以下'
            WHEN c.age < 35 THEN '25-34岁'
            WHEN c.age < 45 THEN '35-44岁'
            ELSE '45岁及以上' END AS age_band,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY age_band
 ORDER BY age_band ASC"""),
    dict(f="qfam_customer_mixed.py", q="下单最多的10个客户",
         nq=None, nsql="""
SELECT c.customer_name, COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c.customer_id, c.customer_name
 ORDER BY order_cnt DESC
 LIMIT 10"""),
    dict(f="qfam_customer_mixed.py", q="日GMV超过3万元的日期有多少天",
         nq=None, nsql="""
SELECT COUNT(*) AS day_cnt
  FROM (SELECT DATE(order_date) AS stat_date, SUM(payment_amount) AS day_gmv
          FROM fact_orders
         WHERE order_status IN (1, 2, 3, 5)
         GROUP BY stat_date
        HAVING SUM(payment_amount) > 30000) t"""),
]

by_file = {}
for fx in FIXES:
    by_file.setdefault(fx["f"], []).append(fx)

ok = True
for fname, fixes in by_file.items():
    path = EVAL / fname
    text = path.read_text(encoding="utf-8")
    # 从后往前修, 避免位移影响
    for fx in reversed(fixes):
        q_loc = fx["nq"] or fx["q"]
        loc_pat = re.compile(
            r'add\(\s*"(?P<fam>[^"]+)",\s*"(?P<diff>[^"]+)",\s*"' +
            re.escape(q_loc) + r'",\s*"""')
        m = loc_pat.search(text)
        if not m:
            print(f"FAIL locate {fname} [{q_loc}]")
            ok = False
            continue
        body_end = text.find("\n    add(", m.end())
        if body_end == -1:
            body_end = len(text)
        body = text[m.end():body_end]
        if fx["nsql"] is not None:
            new_sql = fx["nsql"]
            if not body.startswith(new_sql):
                print(f"FAIL prefix {fname} [{q_loc}] body[:60]={body[:60]!r}")
                ok = False
                continue
            old_sql = body[len(new_sql):]
        else:
            if len(body) % 2 != 0 or body[: len(body) // 2] != body[len(body) // 2:]:
                print(f"FAIL doubling {fname} [{q_loc}] len={len(body)}")
                ok = False
                continue
            old_sql = body[: len(body) // 2]
        if not old_sql.startswith("\n") or "SELECT" not in old_sql:
            print(f"FAIL oldshape {fname} [{q_loc}] old[:40]={old_sql[:40]!r}")
            ok = False
            continue
        sql = fx["nsql"] if fx["nsql"] is not None else old_sql
        rebuilt = (f'add("{m.group("fam")}", "{m.group("diff")}", "{q_loc}", """'
                   + sql + '""")')
        text = text[: m.start()] + rebuilt + text[body_end:]
        print(f"FIXED {fname} [{q_loc[:24]}]")
    path.write_text(text, encoding="utf-8")

# 语法自检
import py_compile  # noqa: E402

for fname in by_file:
    try:
        py_compile.compile(str(EVAL / fname), doraise=True)
        print(f"SYNTAX_OK {fname}")
    except py_compile.PyCompileError as e:
        print(f"SYNTAX_FAIL {fname}: {e}")
        ok = False

print("ALL_OK" if ok else "HAS_FAIL")
sys.exit(0 if ok else 1)
