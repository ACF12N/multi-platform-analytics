/*
 ============================================================================
  多平台电商交易数据集 —— 跨平台分析示例查询（共 8 条）
  毕业设计：面向多平台经营的电商商家的智能数据分析系统设计与实现

  使用前提：已在 MySQL 8.x 中导入 schema.sql + data.sql（或
  ecommerce_multi_platform.sql），库名 ecommerce_multi_platform。

  8 条查询依次为：
    Q1 各平台核心经营指标对比（订单量/GMV/客单价/退款率/折扣率）
    Q2 各平台退款率 vs 平台画像目标区间（是否达标）
    Q3 平台佣金成本与结算净额（跨平台利润分析）
    Q4 一级类目 × 平台 GMV 交叉表
    Q5 Top10 商品跨平台表现
    Q6 月度 GMV 趋势 × 平台（2025-01 ~ 2026-11）
    Q7 大促（双11/618）vs 日常 订单量放大倍数
    Q8 分小时订单结构（抖音直播脉冲验证）
 ============================================================================
*/

-- ---------------------------------------------------------------------------
-- Q1 各平台核心经营指标对比
-- 口径：GMV=已支付订单(状态1/2/3/5)实付金额合计；客单价=GMV/已支付订单数；
--       退款率=退款订单数/已支付订单数；折扣率=SUM(优惠金额)/SUM(优惠前总额)（全部下单口径）
-- ---------------------------------------------------------------------------
SELECT p.platform_name                                                        AS 平台,
       COUNT(o.order_id)                                                      AS 订单数,
       ROUND(100 * COUNT(o.order_id) /
             NULLIF((SELECT COUNT(*) FROM fact_orders), 0), 1)                AS 订单占比pct,
       SUM(o.order_status IN (1, 2, 3, 5))                                    AS 已支付订单数,
       ROUND(SUM(o.payment_amount), 2)                                        AS GMV,
       ROUND(SUM(o.payment_amount) / NULLIF(SUM(o.order_status IN (1, 2, 3, 5)), 0), 2) AS 客单价,
       ROUND(100 * SUM(o.order_status = 5) / NULLIF(SUM(o.order_status IN (1, 2, 3, 5)), 0), 2) AS 退款率pct,
       ROUND(100 * SUM(o.discount_amount) / NULLIF(SUM(o.total_amount), 0), 2) AS 折扣率pct,
       ROUND(100 * SUM(o.order_status = 3) / COUNT(o.order_id), 2)            AS 完成率pct
FROM dim_platform p
         JOIN fact_orders o ON o.platform_id = p.platform_id
GROUP BY p.platform_id, p.platform_name
ORDER BY GMV DESC;

-- ---------------------------------------------------------------------------
-- Q2 各平台退款率 vs 画像目标区间
-- dim_platform.refund_rate_min/max 为画像设计区间，actual 为实际生成结果
-- ---------------------------------------------------------------------------
SELECT p.platform_name                                                     AS 平台,
       CONCAT(ROUND(p.refund_rate_min * 100, 1), '%~', ROUND(p.refund_rate_max * 100, 1), '%') AS 画像区间,
       CONCAT(ROUND(100 * SUM(o.order_status = 5) / NULLIF(SUM(o.order_status IN (1, 2, 3, 5)), 0), 2), '%') AS 实际退款率,
       ROUND(SUM(CASE WHEN o.order_status = 5 THEN o.payment_amount ELSE 0 END), 2) AS 退款金额,
       CASE
           WHEN 100 * SUM(o.order_status = 5) / NULLIF(SUM(o.order_status IN (1, 2, 3, 5)), 0)
                    BETWEEN p.refund_rate_min * 100 AND p.refund_rate_max * 100
               THEN '达标'
           ELSE '超出区间' END                                             AS 判定
FROM dim_platform p
         JOIN fact_orders o ON o.platform_id = p.platform_id
GROUP BY p.platform_id, p.platform_name, p.refund_rate_min, p.refund_rate_max
ORDER BY p.platform_id;

-- ---------------------------------------------------------------------------
-- Q3 平台佣金成本与结算净额（跨平台利润分析，基于 fact_settlement）
-- 结算净额 = 实付金额 - 平台佣金 - 退款金额（退款单佣金不退，净额为负）
-- ---------------------------------------------------------------------------
SELECT p.platform_name                                            AS 平台,
       CONCAT(ROUND(p.commission_rate * 100, 2), '%')             AS 协议佣金率,
       p.settlement_cycle_days                                    AS 平台账期Tn,
       COUNT(s.settlement_id)                                     AS 结算单量,
       ROUND(SUM(s.gross_amount), 2)                              AS 实付合计,
       ROUND(SUM(s.commission_amount), 2)                         AS 平台佣金,
       ROUND(100 * SUM(s.commission_amount) / NULLIF(SUM(s.gross_amount), 0), 2) AS 实际加权佣金率pct,
       ROUND(SUM(s.refund_amount), 2)                             AS 退款扣回,
       ROUND(SUM(s.settlement_amount), 2)                         AS 结算净额,
       SUM(s.settlement_status = 0)                               AS 待结算单量,
       ROUND(SUM(CASE WHEN s.settlement_status = 0 THEN s.settlement_amount ELSE 0 END), 2) AS 待结算金额
FROM dim_platform p
         JOIN fact_settlement s ON s.platform_id = p.platform_id
GROUP BY p.platform_id, p.platform_name, p.commission_rate, p.settlement_cycle_days
ORDER BY p.platform_id;

-- ---------------------------------------------------------------------------
-- Q4 一级类目 × 平台 GMV 交叉表（透视）
-- 商品挂二级类目，经 parent_id 汇总到一级类目
-- ---------------------------------------------------------------------------
SELECT c1.category_name                                                     AS 一级类目,
       ROUND(SUM(CASE WHEN o.platform_id = 1 THEN o.payment_amount ELSE 0 END), 2) AS 淘宝GMV,
       ROUND(SUM(CASE WHEN o.platform_id = 2 THEN o.payment_amount ELSE 0 END), 2) AS 京东GMV,
       ROUND(SUM(CASE WHEN o.platform_id = 3 THEN o.payment_amount ELSE 0 END), 2) AS 拼多多GMV,
       ROUND(SUM(CASE WHEN o.platform_id = 4 THEN o.payment_amount ELSE 0 END), 2) AS 抖音GMV,
       ROUND(SUM(o.payment_amount), 2)                                       AS 合计GMV
FROM fact_orders o
         JOIN fact_order_items it ON it.order_id = o.order_id
         JOIN dim_product pr ON pr.product_id = it.product_id
         JOIN dim_category c2 ON c2.category_id = pr.category_id
         JOIN dim_category c1 ON c1.category_id = c2.parent_id
WHERE o.order_status IN (1, 2, 3, 5)
GROUP BY c1.category_id, c1.category_name
ORDER BY 合计GMV DESC;

-- ---------------------------------------------------------------------------
-- Q5 Top10 商品（按已支付口径成交额）跨平台表现
-- ---------------------------------------------------------------------------
SELECT pr.product_code                                          AS 商品编码,
       pr.product_name                                          AS 商品名称,
       pr.brand                                                 AS 品牌,
       g.total_qty                                              AS 总销量,
       ROUND(g.total_gmv, 2)                                    AS 总GMV,
       ROUND(g.tb_gmv, 2)                                       AS 淘宝GMV,
       ROUND(g.jd_gmv, 2)                                       AS 京东GMV,
       ROUND(g.pdd_gmv, 2)                                      AS 拼多多GMV,
       ROUND(g.dy_gmv, 2)                                       AS 抖音GMV
FROM (SELECT it.product_id,
             SUM(CASE WHEN o.platform_id = 1 THEN it.total_amount ELSE 0 END) AS tb_gmv,
             SUM(CASE WHEN o.platform_id = 2 THEN it.total_amount ELSE 0 END) AS jd_gmv,
             SUM(CASE WHEN o.platform_id = 3 THEN it.total_amount ELSE 0 END) AS pdd_gmv,
             SUM(CASE WHEN o.platform_id = 4 THEN it.total_amount ELSE 0 END) AS dy_gmv,
             SUM(it.total_amount)                                            AS total_gmv,
             SUM(it.quantity)                                                AS total_qty
      FROM fact_order_items it
               JOIN fact_orders o ON o.order_id = it.order_id
      WHERE o.order_status IN (1, 2, 3, 5)
      GROUP BY it.product_id) g
         JOIN dim_product pr ON pr.product_id = g.product_id
ORDER BY g.total_gmv DESC
LIMIT 10;

-- ---------------------------------------------------------------------------
-- Q6 月度 GMV 趋势 × 平台（2025-01 ~ 2026-11）
-- ---------------------------------------------------------------------------
SELECT DATE_FORMAT(o.order_date, '%Y-%m')                                    AS 月份,
       ROUND(SUM(CASE WHEN o.platform_id = 1 THEN o.payment_amount ELSE 0 END), 2) AS 淘宝GMV,
       ROUND(SUM(CASE WHEN o.platform_id = 2 THEN o.payment_amount ELSE 0 END), 2) AS 京东GMV,
       ROUND(SUM(CASE WHEN o.platform_id = 3 THEN o.payment_amount ELSE 0 END), 2) AS 拼多多GMV,
       ROUND(SUM(CASE WHEN o.platform_id = 4 THEN o.payment_amount ELSE 0 END), 2) AS 抖音GMV,
       COUNT(*)                                                            AS 订单数
FROM fact_orders o
GROUP BY 月份
ORDER BY 月份;

-- ---------------------------------------------------------------------------
-- Q7 大促 vs 日常 订单量放大倍数
-- 双11窗口：2025-11-01~11-11；对照基线：2025-10-08~10-31（避开国庆）
-- 618窗口：2025-06-01~06-18；对照基线：2025-05-09~05-31（避开五一）
-- ---------------------------------------------------------------------------
SELECT p.platform_name                                                        AS 平台,
       ROUND(SUM(CASE WHEN d BETWEEN '2025-11-01' AND '2025-11-11' THEN cnt END) / 11.0, 1) AS 双11日均,
       ROUND(SUM(CASE WHEN d BETWEEN '2025-10-08' AND '2025-10-31' THEN cnt END) / 24.0, 1) AS 十月日均,
       ROUND(SUM(CASE WHEN d BETWEEN '2025-11-01' AND '2025-11-11' THEN cnt END) / 11.0 /
             NULLIF(SUM(CASE WHEN d BETWEEN '2025-10-08' AND '2025-10-31' THEN cnt END) / 24.0, 0), 2) AS 双11倍数,
       ROUND(SUM(CASE WHEN d BETWEEN '2025-06-01' AND '2025-06-18' THEN cnt END) / 18.0, 1) AS 618日均,
       ROUND(SUM(CASE WHEN d BETWEEN '2025-05-09' AND '2025-05-31' THEN cnt END) / 23.0, 1) AS 五月日均,
       ROUND(SUM(CASE WHEN d BETWEEN '2025-06-01' AND '2025-06-18' THEN cnt END) / 18.0 /
             NULLIF(SUM(CASE WHEN d BETWEEN '2025-05-09' AND '2025-05-31' THEN cnt END) / 23.0, 0), 2) AS 618倍数
FROM (SELECT o.platform_id, DATE(o.order_date) AS d, COUNT(*) AS cnt
      FROM fact_orders o
      WHERE o.order_date >= '2025-05-01' AND o.order_date < '2025-12-01'
      GROUP BY o.platform_id, DATE(o.order_date)) day_cnt
         JOIN dim_platform p ON p.platform_id = day_cnt.platform_id
GROUP BY p.platform_id, p.platform_name
ORDER BY p.platform_id;

-- ---------------------------------------------------------------------------
-- Q8 分小时订单结构（验证抖音直播脉冲：19-23 点集中下单）
-- ---------------------------------------------------------------------------
SELECT HOUR(o.order_date)                                                   AS 小时,
       SUM(o.platform_id = 1)                                               AS 淘宝订单,
       SUM(o.platform_id = 2)                                               AS 京东订单,
       SUM(o.platform_id = 3)                                               AS 拼多多订单,
       SUM(o.platform_id = 4)                                               AS 抖音订单,
       ROUND(100 * SUM(o.platform_id = 4) /
             NULLIF((SELECT COUNT(*) FROM fact_orders WHERE platform_id = 4), 0), 1) AS 抖音占比pct,
       ROUND(100 * SUM(o.platform_id = 1) /
             NULLIF((SELECT COUNT(*) FROM fact_orders WHERE platform_id = 1), 0), 1) AS 淘宝占比pct
FROM fact_orders o
GROUP BY HOUR(o.order_date)
ORDER BY HOUR(o.order_date);
