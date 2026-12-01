"""评测集族 A：P 平台维度 40 条 + T 时间维度 40 条。"""

def register(add):
    PLAT = [("淘宝", 1), ("京东", 2), ("拼多多", 3), ("抖音", 4)]

    # ---------- P 平台（目标 40） ----------
    add("平台", "中", "各平台的GMV、订单量和客单价对比", """
SELECT p.platform_name, COUNT(DISTINCT o.order_id) AS order_cnt,
       ROUND(SUM(o.payment_amount), 2) AS gmv,
       ROUND(SUM(o.payment_amount) / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS avg_order_amount
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
 ORDER BY gmv DESC""")

    for name, pid in PLAT:  # 16
        add("平台", "易", f"{name}的GMV是多少", f"""
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5) AND platform_id = {pid}""")
        add("平台", "易", f"{name}一共成交了多少笔订单", f"""
SELECT COUNT(DISTINCT order_id) AS order_cnt
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5) AND platform_id = {pid}""")
        add("平台", "易", f"{name}的客单价是多少", f"""
SELECT ROUND(SUM(payment_amount) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_order_amount
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5) AND platform_id = {pid}""")
        add("平台", "中", f"{name}的退款率是多少", f"""
SELECT ROUND(100 * SUM(order_status = 5) / NULLIF(COUNT(order_id), 0), 2) AS refund_rate_pct
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5) AND platform_id = {pid}""")

    add("平台", "中", "各平台一共卖了多少件商品（按订单明细统计）", """
SELECT p.platform_name, SUM(i.quantity) AS total_qty
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
 ORDER BY total_qty DESC""")

    for name, pid in PLAT:  # 4 折扣率
        add("平台", "中", f"{name}的折扣率是多少", f"""
SELECT ROUND(100 * SUM(discount_amount) / NULLIF(SUM(total_amount), 0), 2) AS discount_pct
  FROM fact_orders
 WHERE platform_id = {pid}""")

    add("平台", "中", "各平台的退款金额合计", """
SELECT p.platform_name, ROUND(SUM(CASE WHEN o.order_status = 5 THEN o.payment_amount ELSE 0 END), 2) AS refund_gmv
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
 ORDER BY refund_gmv DESC""")

    add("平台", "易", "四个平台的佣金费率分别是多少", """
SELECT platform_name, commission_rate
  FROM dim_platform
 ORDER BY platform_id""")
    add("平台", "易", "各平台的大促放大倍数", """
SELECT platform_name, promo_multiplier
  FROM dim_platform
 ORDER BY platform_id""")
    add("平台", "易", "各平台配置的核心下单时段", """
SELECT platform_name, peak_hour_start, peak_hour_end
  FROM dim_platform
 ORDER BY platform_id""")
    add("平台", "易", "GMV最高的平台是哪个", """
SELECT p.platform_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
 ORDER BY gmv DESC
 LIMIT 1""")
    add("平台", "易", "哪个平台的订单量最多", """
SELECT p.platform_name, COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
 ORDER BY order_cnt DESC
 LIMIT 1""")
    add("平台", "中", "哪个平台的客单价最高", """
SELECT p.platform_name,
       ROUND(SUM(o.payment_amount) / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS avg_order_amount
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name
 ORDER BY avg_order_amount DESC
 LIMIT 1""")

    add("平台", "中", "京东的GMV比淘宝少多少", """
SELECT ROUND(MAX(CASE WHEN o.platform_id = 2 THEN o.payment_amount END) -
             MAX(CASE WHEN o.platform_id = 1 THEN o.payment_amount END), 2) AS diff_gmv
  FROM (SELECT platform_id, SUM(payment_amount) AS payment_amount
          FROM fact_orders
         WHERE order_status IN (1, 2, 3, 5)
         GROUP BY platform_id) o""")
    add("平台", "中", "淘宝和拼多多的GMV合计是多少", """
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5) AND platform_id IN (1, 3)""")
    add("平台", "中", "抖音的GMV占四平台总GMV的比例是多少（百分比）", """
SELECT ROUND(100 * SUM(CASE WHEN platform_id = 4 THEN payment_amount ELSE 0 END) /
             NULLIF(SUM(payment_amount), 0), 2) AS dy_gmv_pct
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)""")

    add("平台", "中", "各平台的结算净额是多少", """
SELECT p.platform_name, ROUND(SUM(s.settlement_amount), 2) AS settlement_net
  FROM fact_settlement s
  JOIN dim_platform p ON p.platform_id = s.platform_id
 GROUP BY p.platform_id, p.platform_name
 ORDER BY settlement_net DESC""")
    add("平台", "中", "各平台收取的佣金合计", """
SELECT p.platform_name, ROUND(SUM(s.commission_amount), 2) AS commission_total
  FROM fact_settlement s
  JOIN dim_platform p ON p.platform_id = s.platform_id
 GROUP BY p.platform_id, p.platform_name
 ORDER BY commission_total DESC""")

    add("平台", "中", "2026年各平台的GMV", """
SELECT p.platform_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
   AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01'
 GROUP BY p.platform_id, p.platform_name
 ORDER BY gmv DESC""")
    add("平台", "中", "2025年双11当天各平台的GMV", """
SELECT p.platform_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
   AND DATE(o.order_date) = '2025-11-11'
 GROUP BY p.platform_id, p.platform_name
 ORDER BY gmv DESC""")
    add("平台", "中", "618当天各平台的订单量", """
SELECT p.platform_name, COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
   AND DATE(o.order_date) = '2025-06-18'
 GROUP BY p.platform_id, p.platform_name
 ORDER BY order_cnt DESC""")

    add("平台", "中", "各平台已结算的订单笔数", """
SELECT p.platform_name, COUNT(DISTINCT s.settlement_id) AS settled_cnt
  FROM fact_settlement s
  JOIN dim_platform p ON p.platform_id = s.platform_id
 WHERE s.settlement_status = 1
 GROUP BY p.platform_id, p.platform_name
 ORDER BY settled_cnt DESC""")
    add("平台", "中", "各平台的待结算金额", """
SELECT p.platform_name, ROUND(SUM(s.gross_amount), 2) AS pending_gmv
  FROM fact_settlement s
  JOIN dim_platform p ON p.platform_id = s.platform_id
 WHERE s.settlement_status = 0
 GROUP BY p.platform_id, p.platform_name
 ORDER BY pending_gmv DESC""")
    add("平台", "中", "各平台平均每笔订单的优惠金额", """
SELECT p.platform_name,
       ROUND(SUM(o.discount_amount) / NULLIF(COUNT(o.order_id), 0), 2) AS avg_discount
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 GROUP BY p.platform_id, p.platform_name
 ORDER BY avg_discount DESC""")

    # ---------- T 时间（目标 40） ----------
    add("时间", "易", "全平台每月GMV趋势", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_month
 ORDER BY stat_month ASC""")
    add("时间", "中", "每月订单量趋势", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month,
       COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_month
 ORDER BY stat_month ASC""")
    add("时间", "中", "每月客单价趋势", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month,
       ROUND(SUM(o.payment_amount) / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS avg_order_amount
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_month
 ORDER BY stat_month ASC""")
    add("时间", "中", "每月退款率趋势", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month,
       ROUND(100 * SUM(o.order_status = 5) / NULLIF(COUNT(o.order_id), 0), 2) AS refund_rate_pct
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_month
 ORDER BY stat_month ASC""")
    add("时间", "中", "2026年上半年各平台每月GMV趋势", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month,
       ROUND(SUM(CASE WHEN o.platform_id = 1 THEN o.payment_amount ELSE 0 END), 2) AS tb_gmv,
       ROUND(SUM(CASE WHEN o.platform_id = 2 THEN o.payment_amount ELSE 0 END), 2) AS jd_gmv,
       ROUND(SUM(CASE WHEN o.platform_id = 3 THEN o.payment_amount ELSE 0 END), 2) AS pdd_gmv,
       ROUND(SUM(CASE WHEN o.platform_id = 4 THEN o.payment_amount ELSE 0 END), 2) AS dy_gmv
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
   AND o.order_date >= '2026-01-01' AND o.order_date < '2026-07-01'
 GROUP BY stat_month
 ORDER BY stat_month ASC""")
    add("时间", "中", "2025年每个月的GMV", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
   AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01'
 GROUP BY stat_month
 ORDER BY stat_month ASC""")
    add("时间", "中", "2026年每个月的GMV", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
   AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01'
 GROUP BY stat_month
 ORDER BY stat_month ASC""")
    add("时间", "易", "GMV最高的月份是哪个月", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_month
 ORDER BY gmv DESC
 LIMIT 1""")
    add("时间", "易", "GMV最低的月份是哪个月", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_month
 ORDER BY gmv ASC
 LIMIT 1""")

    add("时间", "易", "2025年双11当天的GMV是多少", """
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5) AND DATE(order_date) = '2025-11-11'""")
    add("时间", "易", "2025年双11当天成交了多少笔订单", """
SELECT COUNT(DISTINCT order_id) AS order_cnt
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5) AND DATE(order_date) = '2025-11-11'""")
    add("时间", "易", "2025年618当天的GMV是多少", """
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5) AND DATE(order_date) = '2025-06-18'""")
    add("时间", "易", "2025年618当天成交了多少笔订单", """
SELECT COUNT(DISTINCT order_id) AS order_cnt
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5) AND DATE(order_date) = '2025-06-18'""")
    add("时间", "中", "日GMV最高的5天是哪些", """
SELECT DATE(o.order_date) AS stat_date, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_date
 ORDER BY gmv DESC
 LIMIT 5""")
    add("时间", "难", "2025年双11当天GMV是日常日均GMV的多少倍", """
SELECT ROUND((SELECT SUM(payment_amount)
                FROM fact_orders
               WHERE order_status IN (1, 2, 3, 5)
                 AND DATE(order_date) = '2025-11-11') /
             NULLIF(AVG(daily.gmv), 0), 2) AS promo_ratio
  FROM (SELECT DATE(order_date) AS d, SUM(payment_amount) AS gmv
          FROM fact_orders
         WHERE order_status IN (1, 2, 3, 5)
         GROUP BY DATE(order_date)) daily""")

    add("时间", "中", "每天的订单量按下单日期分布", """
SELECT DATE(o.order_date) AS stat_date, COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_date
 ORDER BY stat_date ASC""")
    add("时间", "易", "双11当月的GMV是多少", """
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)
   AND order_date >= '2025-11-01' AND order_date < '2025-12-01'""")
    add("时间", "易", "618当月的GMV是多少", """
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)
   AND order_date >= '2025-06-01' AND order_date < '2025-07-01'""")

    add("时间", "中", "抖音在晚上19点到23点的订单量是多少", """
SELECT COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
   AND o.platform_id = 4
   AND HOUR(o.order_date) >= 19 AND HOUR(o.order_date) <= 23""")
    add("时间", "中", "抖音晚间19-23点的GMV占其总GMV的比例（百分比）", """
SELECT ROUND(100 * SUM(CASE WHEN HOUR(o.order_date) >= 19 AND HOUR(o.order_date) <= 23
                            THEN o.payment_amount ELSE 0 END) /
             NULLIF(SUM(o.payment_amount), 0), 2) AS night_gmv_pct
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = 4""")
    add("时间", "中", "各平台订单量按小时分布", """
SELECT p.platform_name, HOUR(o.order_date) AS hour_of_day,
       COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY p.platform_id, p.platform_name, hour_of_day
 ORDER BY p.platform_id, hour_of_day ASC""")
    add("时间", "中", "全部订单按小时分布（0-23点）", """
SELECT HOUR(o.order_date) AS hour_of_day, COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY hour_of_day
 ORDER BY hour_of_day ASC""")

    add("时间", "中", "2025年和2026年的GMV对比", """
SELECT YEAR(o.order_date) AS stat_year, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_year
 ORDER BY stat_year ASC""")
    add("时间", "中", "各季度的GMV", """
SELECT CONCAT(YEAR(o.order_date), '-Q', QUARTER(o.order_date)) AS stat_quarter,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_quarter
 ORDER BY stat_quarter ASC""")
    add("时间", "中", "2026年各季度的GMV", """
SELECT CONCAT(YEAR(o.order_date), '-Q', QUARTER(o.order_date)) AS stat_quarter,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
   AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01'
 GROUP BY stat_quarter
 ORDER BY stat_quarter ASC""")
    add("时间", "中", "每月新增的注册客户数", """
SELECT DATE_FORMAT(register_date, '%Y-%m') AS stat_month, COUNT(*) AS new_customer_cnt
  FROM dim_customer
 GROUP BY stat_month
 ORDER BY stat_month ASC""")
    add("时间", "易", "2025年11月的GMV是多少", """
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)
   AND order_date >= '2025-11-01' AND order_date < '2025-12-01'""")
    add("时间", "易", "2026年10月成交了多少笔订单", """
SELECT COUNT(DISTINCT order_id) AS order_cnt
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)
   AND order_date >= '2026-10-01' AND order_date < '2026-11-01'""")

    add("时间", "中", "最近30天（截至2026-11-10）的GMV", """
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)
   AND order_date >= '2026-10-12' AND order_date <= '2026-11-10 23:59:59'""")
    add("时间", "中", "2025年春节假期（1月28日至2月4日）的GMV", """
SELECT ROUND(SUM(payment_amount), 2) AS gmv
  FROM fact_orders
 WHERE order_status IN (1, 2, 3, 5)
   AND DATE(order_date) BETWEEN '2025-01-28' AND '2025-02-04'""")
    add("时间", "中", "按计划结算日期统计每月结算净额趋势", """
SELECT DATE_FORMAT(s.settle_date, '%Y-%m') AS settle_month,
       ROUND(SUM(s.settlement_amount), 2) AS settlement_net
  FROM fact_settlement s
 GROUP BY settle_month
 ORDER BY settle_month ASC""")
    add("时间", "中", "按计划结算日期统计每月平台佣金趋势", """
SELECT DATE_FORMAT(s.settle_date, '%Y-%m') AS settle_month,
       ROUND(SUM(s.commission_amount), 2) AS commission_total
  FROM fact_settlement s
 GROUP BY settle_month
 ORDER BY settle_month ASC""")
    add("时间", "中", "每月已退款订单数", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month,
       COUNT(DISTINCT o.order_id) AS refund_cnt
  FROM fact_orders o
 WHERE o.order_status = 5
 GROUP BY stat_month
 ORDER BY stat_month ASC""")
    add("时间", "中", "各平台2025年的GMV", """
SELECT p.platform_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
   AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01'
 GROUP BY p.platform_id, p.platform_name
 ORDER BY gmv DESC""")
    add("时间", "中", "各平台2026年的GMV", """
SELECT p.platform_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_platform p ON p.platform_id = o.platform_id
 WHERE o.order_status IN (1, 2, 3, 5)
   AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01'
 GROUP BY p.platform_id, p.platform_name
 ORDER BY gmv DESC""")
    add("时间", "中", "每月的商品销量（按明细统计）", """
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS stat_month, SUM(i.quantity) AS total_qty
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_month
 ORDER BY stat_month ASC""")
    add("时间", "难", "订单量最多的季度是哪个", """
SELECT CONCAT(YEAR(o.order_date), '-Q', QUARTER(o.order_date)) AS stat_quarter,
       COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY stat_quarter
 ORDER BY order_cnt DESC
 LIMIT 1""")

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
