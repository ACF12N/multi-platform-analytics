"""评测集族 C：U 客户画像 20 条 + G 综合与口语化 30 条。"""


def register(add):
    # ---------- U 客户画像（目标 20） ----------
    add("客户画像", "易", "一共有多少个客户", """
SELECT COUNT(*) AS customer_cnt FROM dim_customer""")
    add("客户画像", "中", "各会员等级的客户数", """
SELECT CASE member_level WHEN 0 THEN '普通会员' WHEN 1 THEN '青铜会员' WHEN 2 THEN '白银会员'
            WHEN 3 THEN '黄金会员' WHEN 4 THEN '钻石会员' END AS member_level_name,
       COUNT(*) AS customer_cnt
  FROM dim_customer
 GROUP BY member_level
 ORDER BY member_level ASC""")
    add("客户画像", "易", "钻石会员有多少人", """
SELECT COUNT(*) AS diamond_cnt FROM dim_customer WHERE member_level = 4""")
    add("客户画像", "易", "黄金会员有多少人", """
SELECT COUNT(*) AS gold_cnt FROM dim_customer WHERE member_level = 3""")
    add("客户画像", "中", "钻石会员贡献的销售额", """
SELECT ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5) AND c.member_level = 4""")
    add("客户画像", "中", "各会员等级的客单价", """
SELECT member_level, ROUND(SUM(o.payment_amount) / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS aov
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY member_level
 ORDER BY member_level ASC""")
    add("客户画像", "易", "2026年新增了多少客户", """
SELECT COUNT(*) AS new_2026_cnt
  FROM dim_customer
 WHERE register_date >= '2026-01-01' AND register_date < '2027-01-01'""")
    add("客户画像", "中", "订单量最多的10个省份", """
SELECT c.province, COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c.province
 ORDER BY order_cnt DESC
 LIMIT 10""")
    add("客户画像", "中", "销售额最高的10个省份", """
SELECT c.province, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c.province
 ORDER BY gmv DESC
 LIMIT 10""")
    add("客户画像", "易", "广东省有多少笔已支付订单", """
SELECT COUNT(*) AS gd_order_cnt
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5) AND c.province = '广东'""")
    add("客户画像", "中", "订单量最多的10个城市", """
SELECT c.city, COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c.city
 ORDER BY order_cnt DESC
 LIMIT 10""")
    add("客户画像", "中", "男性和女性客户的订单量各是多少", """
SELECT CASE c.gender WHEN 1 THEN '男' WHEN 2 THEN '女' END AS gender_name,
       COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5) AND c.gender IN (1, 2)
 GROUP BY c.gender
 ORDER BY c.gender ASC""")
    add("客户画像", "中", "女性客户订单量占比（百分比）", """
SELECT ROUND(100 * COUNT(DISTINCT CASE WHEN c.gender = 2 THEN o.order_id END) /
             NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS female_pct
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5)""")
    add("客户画像", "中", "男性和女性客户的销售额各是多少", """
SELECT CASE c.gender WHEN 1 THEN '男' WHEN 2 THEN '女' END AS gender_name,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5) AND c.gender IN (1, 2)
 GROUP BY c.gender
 ORDER BY c.gender ASC""")
    add("客户画像", "易", "客户的平均年龄、最大年龄和最小年龄", """
SELECT ROUND(AVG(age), 2) AS avg_age, MAX(age) AS max_age, MIN(age) AS min_age
  FROM dim_customer""")
    add("客户画像", "中", "各年龄段（25岁以下、25-34岁、35-44岁、45岁及以上）的客户数", """
SELECT CASE WHEN age < 25 THEN '25岁以下'
            WHEN age < 35 THEN '25-34岁'
            WHEN age < 45 THEN '35-44岁'
            ELSE '45岁及以上' END AS age_band,
       COUNT(*) AS customer_cnt
  FROM dim_customer
 GROUP BY age_band
 ORDER BY age_band ASC""")
    add("客户画像", "中", "各年龄段（25岁以下、25-34岁、35-44岁、45岁及以上）客户的销售额", """
SELECT CASE WHEN c.age < 25 THEN '25岁以下'
            WHEN c.age < 35 THEN '25-34岁'
            WHEN c.age < 45 THEN '35-44岁'
            ELSE '45岁及以上' END AS age_band,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY age_band
 ORDER BY age_band ASC""")
    add("客户画像", "难", "下单最多的10个客户", """
SELECT c.customer_name, COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_customer c ON c.customer_id = o.customer_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c.customer_id, c.customer_name
 ORDER BY order_cnt DESC
 LIMIT 10""")
    add("客户画像", "易", "发生过退款订单的客户有多少人", """
SELECT COUNT(DISTINCT o.customer_id) AS refund_customer_cnt
  FROM fact_orders o
 WHERE o.order_status = 5""")
    add("客户画像", "难", "下单2次及以上的复购客户有多少人", """
SELECT COUNT(*) AS repeat_customer_cnt
  FROM (SELECT o.customer_id
          FROM fact_orders o
         WHERE o.order_status IN (1, 2, 3, 5)
         GROUP BY o.customer_id
        HAVING COUNT(DISTINCT o.order_id) >= 2) t""")

    # ---------- G 综合与口语化（目标 30） ----------
    add("综合", "中", "618当天和双11当天哪个GMV高，高多少", """
SELECT ROUND(a.gmv - b.gmv, 2) AS diff_amount, a.gmv AS gmv_618, b.gmv AS gmv_1111
  FROM (SELECT ROUND(COALESCE(SUM(payment_amount), 0), 2) AS gmv
          FROM fact_orders
         WHERE order_status IN (1, 2, 3, 5) AND order_date = '2025-06-18') a
 CROSS JOIN (SELECT ROUND(COALESCE(SUM(payment_amount), 0), 2) AS gmv
               FROM fact_orders
              WHERE order_status IN (1, 2, 3, 5) AND order_date = '2025-11-11') b""")
    add("综合", "中", "哪个平台结算净额最高", """
SELECT p.platform_name, ROUND(SUM(t.settlement_amount), 2) AS settlement_net
  FROM fact_settlement t
  JOIN dim_platform p ON p.platform_id = t.platform_id
 GROUP BY p.platform_id, p.platform_name
 ORDER BY settlement_net DESC
 LIMIT 1""")
    add("综合", "中", "平均佣金率最低（扣点最少）的平台是哪家", """
SELECT p.platform_name, ROUND(AVG(t.commission_rate), 4) AS avg_rate
  FROM fact_settlement t
  JOIN dim_platform p ON p.platform_id = t.platform_id
 GROUP BY p.platform_id, p.platform_name
 ORDER BY avg_rate ASC
 LIMIT 1""")
    add("综合", "中", "客单价最高和最低的平台相差多少元", """
SELECT ROUND(MAX(aov) - MIN(aov), 2) AS aov_diff
  FROM (SELECT o.platform_id,
               SUM(o.payment_amount) / NULLIF(COUNT(DISTINCT o.order_id), 0) AS aov
          FROM fact_orders o
         WHERE o.order_status IN (1, 2, 3, 5)
         GROUP BY o.platform_id) t""")
    add("综合", "中", "退款率最高和最低的平台相差多少个百分点", """
SELECT ROUND(MAX(r) - MIN(r), 2) AS refund_gap
  FROM (SELECT platform_id,
               100 * SUM(order_status = 5) / NULLIF(COUNT(*), 0) AS r
          FROM fact_orders
         WHERE order_status IN (1, 2, 3, 5)
         GROUP BY platform_id) t""")
    add("综合", "中", "全平台整体退款率是多少（百分比）", """
SELECT ROUND(100 * SUM(order_status = 5) / NULLIF(COUNT(*), 0), 2) AS refund_rate
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)""")
    add("综合", "中", "全平台订单的平均折扣率是多少", """
SELECT ROUND(100 * SUM(discount_amount) / NULLIF(SUM(total_amount), 0), 2) AS discount_pct
  FROM fact_orders""")
    add("综合", "中", "GMV排名第二的平台是哪个", """
SELECT p.platform_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
 ORDER BY gmv DESC
 LIMIT 1 OFFSET 1""")
    add("综合", "中", "订单量排名第三的平台是哪个", """
SELECT p.platform_name, COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
 ORDER BY order_cnt DESC
 LIMIT 1 OFFSET 2""")
    add("综合", "中", "GMV最低的一级类目是哪个", """
SELECT c1.category_name, ROUND(SUM(i.total_amount), 2) AS gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
  JOIN dim_category c2 ON c2.category_id = pr.category_id
  JOIN dim_category c1 ON c1.category_id = c2.parent_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c1.category_id, c1.category_name
 ORDER BY gmv ASC
 LIMIT 1""")
    add("综合", "中", "退款率最高和最低的平台分别是谁", """
SELECT p.platform_name,
       ROUND(100 * SUM(o.order_status = 5) / NULLIF(COUNT(*), 0), 2) AS refund_rate
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
 ORDER BY refund_rate DESC""")
    add("综合", "中", "2026年GMV比2025年多了多少", """
SELECT ROUND(COALESCE(SUM(CASE WHEN order_date >= '2026-01-01' THEN payment_amount END), 0)
           - COALESCE(SUM(CASE WHEN order_date < '2026-01-01' THEN payment_amount END), 0), 2)
       AS diff_amount
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)""")
    add("综合", "难", "月度GMV最高和最低的月份相差多少", """
SELECT ROUND(MAX(m.gmv) - MIN(m.gmv), 2) AS month_gap
  FROM (SELECT DATE_FORMAT(order_date, '%Y-%m') AS ym,
               SUM(payment_amount) AS gmv
          FROM fact_orders
         WHERE order_status IN (1, 2, 3, 5)
         GROUP BY DATE_FORMAT(order_date, '%Y-%m')) m""")
    add("综合", "中", "客单价超过300元的平台有几个", """
SELECT COUNT(*) AS platform_cnt
  FROM (SELECT platform_id,
               SUM(payment_amount) / NULLIF(COUNT(DISTINCT order_id), 0) AS aov
          FROM fact_orders
         WHERE order_status IN (1, 2, 3, 5)
         GROUP BY platform_id
        HAVING aov > 300) t""")
    add("综合", "中", "GMV超过1000万元的平台有哪些", """
SELECT p.platform_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
HAVING SUM(o.payment_amount) > 10000000
 ORDER BY gmv DESC""")
    add("综合", "难", "日GMV超过3万元的日期有多少天", """
SELECT COUNT(*) AS day_cnt
  FROM (SELECT DATE(order_date) AS stat_date, SUM(payment_amount) AS day_gmv
          FROM fact_orders
         WHERE order_status IN (1, 2, 3, 5)
         GROUP BY stat_date
        HAVING SUM(payment_amount) > 30000) t""")
    add("综合", "难", "2025年和2026年的退款率哪个更高", """
SELECT y, ROUND(100 * refund_cnt / NULLIF(order_cnt, 0), 2) AS refund_rate
  FROM (SELECT CASE WHEN order_date < '2026-01-01' THEN 2025 ELSE 2026 END AS y,
               COUNT(*) AS order_cnt,
               SUM(order_status = 5) AS refund_cnt
          FROM fact_orders
         WHERE order_status IN (1, 2, 3, 5)
         GROUP BY CASE WHEN order_date < '2026-01-01' THEN 2025 ELSE 2026 END) t
 ORDER BY refund_rate DESC""")
    add("综合", "易", "佣金率最高和最低的平台分别是谁", """
SELECT platform_name, commission_rate
  FROM dim_platform
 ORDER BY commission_rate DESC""")
    add("综合", "中", "整体抽成比例（佣金占结算基数的百分比）是多少", """
SELECT ROUND(100 * SUM(commission_amount) / NULLIF(SUM(gross_amount), 0), 2) AS overall_rate
  FROM fact_settlement""")
    add("综合", "中", "店铺数量最多的平台是哪家", """
SELECT p.platform_name, COUNT(s.store_id) AS store_cnt
  FROM dim_store s
  JOIN dim_platform p ON p.platform_id = s.platform_id
 GROUP BY p.platform_id, p.platform_name
 ORDER BY store_cnt DESC
 LIMIT 1""")
    add("综合", "易", "各平台实际收取的平均佣金率是多少", """
SELECT p.platform_name, ROUND(AVG(t.commission_rate), 4) AS avg_rate
  FROM fact_settlement t
  JOIN dim_platform p ON p.platform_id = t.platform_id
 GROUP BY p.platform_id, p.platform_name
 ORDER BY avg_rate DESC""")
    add("综合", "中", "抖音19-23点的销售额占抖音总销售额的百分比", """
SELECT ROUND(100 * SUM(CASE WHEN HOUR(order_date) BETWEEN 19 AND 23
                            THEN payment_amount END) / NULLIF(SUM(payment_amount), 0), 2)
       AS night_pct
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5) AND platform_id = 4""")
    add("综合", "中", "各支付方式的订单量分布", """
SELECT payment_method, COUNT(DISTINCT order_id) AS order_cnt
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)
 GROUP BY payment_method
 ORDER BY order_cnt DESC""")
    add("综合", "中", "货到付款的订单占比是多少（百分比）", """
SELECT ROUND(100 * SUM(payment_method = 4) / NULLIF(COUNT(*), 0), 2) AS cod_pct
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)""")
    add("综合", "中", "GMV占比超过20%的平台有哪几个", """
SELECT p.platform_name,
       ROUND(100 * SUM(o.payment_amount) /
             NULLIF((SELECT SUM(payment_amount) FROM fact_orders
                      WHERE order_status IN (1, 2, 3, 5)), 0), 2) AS gmv_pct
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
HAVING SUM(o.payment_amount) >
       0.2 * (SELECT SUM(payment_amount) FROM fact_orders
               WHERE order_status IN (1, 2, 3, 5))
 ORDER BY gmv_pct DESC""")
    add("综合", "易", "无需结算（结算状态3）的订单有多少笔", """
SELECT COUNT(*) AS no_settle_cnt FROM fact_orders WHERE settlement_status = 3""")
    add("综合", "中", "待支付（状态0）的订单有多少笔、金额多少", """
SELECT COUNT(*) AS pending_cnt, ROUND(SUM(total_amount), 2) AS pending_amount
  FROM fact_orders
 WHERE order_status = 0""")
    add("综合", "易", "已取消（状态4）的订单有多少笔", """
SELECT COUNT(*) AS cancelled_cnt FROM fact_orders WHERE order_status = 4""")
    add("综合", "中", "已取消订单的金额占全部订单金额的百分比", """
SELECT ROUND(100 * SUM(CASE WHEN order_status = 4 THEN total_amount END) /
             NULLIF(SUM(total_amount), 0), 2) AS cancelled_pct
  FROM fact_orders""")
    add("综合", "难", "客单价超过300元的月份有哪些", """
SELECT ym, ROUND(gmv / NULLIF(order_cnt, 0), 2) AS aov
  FROM (SELECT DATE_FORMAT(order_date, '%Y-%m') AS ym,
               SUM(payment_amount) AS gmv,
               COUNT(DISTINCT order_id) AS order_cnt
          FROM fact_orders
         WHERE order_status IN (1, 2, 3, 5)
         GROUP BY DATE_FORMAT(order_date, '%Y-%m')) t
 HAVING aov > 300
 ORDER BY ym ASC""")
