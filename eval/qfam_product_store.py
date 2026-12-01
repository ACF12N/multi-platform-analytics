"""评测集族 B：C 商品与类目 40 条 + S 店铺与结算 30 条。"""


def register(add):
    PLAT = [("淘宝", 1), ("京东", 2), ("拼多多", 3), ("抖音", 4)]

    # ---------- C 商品与类目（目标 40） ----------
    add("商品类目", "易", "销售额Top10的商品", """
SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 10""")
    add("商品类目", "易", "销售额Top5的商品是哪些", """
SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 5""")
    add("商品类目", "易", "销量Top10的商品", """
SELECT pr.product_name, SUM(i.quantity) AS total_qty
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_qty DESC
 LIMIT 10""")
    add("商品类目", "易", "销售额最高的商品叫什么", """
SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 1""")
    add("商品类目", "易", "卖得最多的商品（按件数）是哪个", """
SELECT pr.product_name, SUM(i.quantity) AS total_qty
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_qty DESC
 LIMIT 1""")
    add("商品类目", "中", "各一级类目的GMV", """
SELECT c1.category_name, ROUND(SUM(i.total_amount), 2) AS gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
  JOIN dim_category c2 ON c2.category_id = pr.category_id
  JOIN dim_category c1 ON c1.category_id = c2.parent_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c1.category_id, c1.category_name
 ORDER BY gmv DESC""")
    add("商品类目", "中", "各一级类目GMV占比（百分比）", """
SELECT c1.category_name,
       ROUND(100 * SUM(i.total_amount) /
             NULLIF((SELECT SUM(i2.total_amount)
                       FROM fact_order_items i2
                       JOIN fact_orders o2 ON o2.order_id = i2.order_id
                      WHERE o2.order_status IN (1, 2, 3, 5)), 0), 2) AS gmv_pct
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
  JOIN dim_category c2 ON c2.category_id = pr.category_id
  JOIN dim_category c1 ON c1.category_id = c2.parent_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c1.category_id, c1.category_name
 ORDER BY gmv_pct DESC""")
    add("商品类目", "中", "二级类目销售额Top10", """
SELECT c2.category_name, ROUND(SUM(i.total_amount), 2) AS gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
  JOIN dim_category c2 ON c2.category_id = pr.category_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c2.category_id, c2.category_name
 ORDER BY gmv DESC
 LIMIT 10""")
    add("商品类目", "中", "每个一级类目下有多少个二级类目", """
SELECT c1.category_name, COUNT(c2.category_id) AS sub_category_cnt
  FROM dim_category c1
  LEFT JOIN dim_category c2 ON c2.parent_id = c1.category_id
 WHERE c1.parent_id = 0
 GROUP BY c1.category_id, c1.category_name
 ORDER BY sub_category_cnt DESC""")
    add("商品类目", "中", "销售额Top10的品牌", """
SELECT pr.brand, ROUND(SUM(i.total_amount), 2) AS gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY pr.brand
 ORDER BY gmv DESC
 LIMIT 10""")
    add("商品类目", "易", "一共有多少个品牌", """
SELECT COUNT(DISTINCT brand) AS brand_cnt FROM dim_product""")
    add("商品类目", "中", "销售额前5的品牌", """
SELECT pr.brand, ROUND(SUM(i.total_amount), 2) AS gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY pr.brand
 ORDER BY gmv DESC
 LIMIT 5""")
    add("商品类目", "易", "在售商品有多少个", """
SELECT COUNT(*) AS onsale_cnt FROM dim_product WHERE status = 1""")
    add("商品类目", "易", "下架商品有多少个", """
SELECT COUNT(*) AS offsale_cnt FROM dim_product WHERE status = 0""")
    add("商品类目", "中", "在售商品带来的销售额", """
SELECT ROUND(SUM(i.total_amount), 2) AS gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5) AND pr.status = 1""")
    add("商品类目", "中", "售价500元以上的商品有多少个", """
SELECT COUNT(*) AS high_price_cnt FROM dim_product WHERE unit_price > 500""")
    add("商品类目", "易", "商品的平均标准售价是多少", """
SELECT ROUND(AVG(unit_price), 2) AS avg_price FROM dim_product""")
    add("商品类目", "中", "售价100元以下、100-500元、500元以上各有多少商品", """
SELECT CASE WHEN unit_price < 100 THEN '100元以下'
            WHEN unit_price <= 500 THEN '100-500元'
            ELSE '500元以上' END AS price_band,
       COUNT(*) AS product_cnt
  FROM dim_product
 GROUP BY price_band
 ORDER BY product_cnt DESC""")
    add("商品类目", "难", "各一级类目在四个平台的GMV", """
SELECT c1.category_name, p.platform_name, ROUND(SUM(i.total_amount), 2) AS gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_platform p ON p.platform_id = o.platform_id
  JOIN dim_product pr ON pr.product_id = i.product_id
  JOIN dim_category c2 ON c2.category_id = pr.category_id
  JOIN dim_category c1 ON c1.category_id = c2.parent_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c1.category_id, c1.category_name, p.platform_id, p.platform_name
 ORDER BY c1.category_name, gmv DESC""")
    add("商品类目", "难", "抖音平台上销售额最高的5个二级类目", """
SELECT c2.category_name, ROUND(SUM(i.total_amount), 2) AS gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
  JOIN dim_category c2 ON c2.category_id = pr.category_id
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = 4
 GROUP BY c2.category_id, c2.category_name
 ORDER BY gmv DESC
 LIMIT 5""")
    add("商品类目", "难", "退款率最高的10个商品（按退款订单数）", """
SELECT pr.product_name, SUM(o.order_status = 5) AS refund_cnt
  FROM fact_orders o
  JOIN fact_order_items i ON i.order_id = o.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY pr.product_id, pr.product_name
 ORDER BY refund_cnt DESC
 LIMIT 10""")
    add("商品类目", "难", "从未产生过退款订单的商品有多少个", """
SELECT COUNT(*) AS no_refund_product_cnt
  FROM dim_product pr
 WHERE pr.product_id NOT IN (SELECT DISTINCT i.product_id
                                FROM fact_order_items i
                                JOIN fact_orders o ON o.order_id = i.order_id
                               WHERE o.order_status = 5)""")
    add("商品类目", "中", "2026年上架的商品有多少个", """
SELECT COUNT(*) AS launch_2026_cnt FROM dim_product WHERE launch_date >= '2026-01-01'""")
    add("商品类目", "中", "2025年上架的商品有多少个", """
SELECT COUNT(*) AS launch_2025_cnt
  FROM dim_product
 WHERE launch_date >= '2025-01-01' AND launch_date < '2026-01-01'""")
    add("商品类目", "中", "销量最高的一级类目", """
SELECT c1.category_name, SUM(i.quantity) AS total_qty
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
  JOIN dim_category c2 ON c2.category_id = pr.category_id
  JOIN dim_category c1 ON c1.category_id = c2.parent_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c1.category_id, c1.category_name
 ORDER BY total_qty DESC
 LIMIT 1""")
    add("商品类目", "中", "商品数量最多的一级类目", """
SELECT c1.category_name, COUNT(pr.product_id) AS product_cnt
  FROM dim_category c1
  LEFT JOIN dim_category c2 ON c2.parent_id = c1.category_id
  LEFT JOIN dim_product pr ON pr.category_id = c2.category_id
 WHERE c1.parent_id = 0
 GROUP BY c1.category_id, c1.category_name
 ORDER BY product_cnt DESC
 LIMIT 1""")
    add("商品类目", "易", "四个平台一共卖了多少件商品", """
SELECT SUM(i.quantity) AS total_qty
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
 WHERE o.order_status IN (1, 2, 3, 5)""")
    add("商品类目", "易", "订单明细的总金额是多少", """
SELECT ROUND(SUM(i.total_amount), 2) AS items_total
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
 WHERE o.order_status IN (1, 2, 3, 5)""")
    add("商品类目", "中", "平均每笔订单包含几件商品", """
SELECT ROUND(SUM(i.quantity) / NULLIF(COUNT(DISTINCT i.order_id), 0), 2) AS avg_qty_per_order
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
 WHERE o.order_status IN (1, 2, 3, 5)""")
    add("商品类目", "中", "各一级类目的商品销量", """
SELECT c1.category_name, SUM(i.quantity) AS total_qty
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
  JOIN dim_category c2 ON c2.category_id = pr.category_id
  JOIN dim_category c1 ON c1.category_id = c2.parent_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY c1.category_id, c1.category_name
 ORDER BY total_qty DESC""")
    add("商品类目", "中", "淘宝上销售额最高的5个商品", """
SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = 1
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 5""")
    add("商品类目", "中", "京东上销售额最高的5个商品", """
SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = 2
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 5""")
    add("商品类目", "中", "拼多多上销售额最高的5个商品", """
SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = 3
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 5""")
    add("商品类目", "中", "抖音上销售额最高的5个商品", """
SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = 4
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 5""")
    add("商品类目", "易", "销售额最高的商品一共卖了多少钱", """
SELECT ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
 WHERE o.order_status IN (1, 2, 3, 5)
   AND i.product_id = (SELECT i2.product_id
                         FROM fact_order_items i2
                         JOIN fact_orders o2 ON o2.order_id = i2.order_id
                        WHERE o2.order_status IN (1, 2, 3, 5)
                        GROUP BY i2.product_id
                        ORDER BY SUM(i2.total_amount) DESC
                        LIMIT 1)""")
    add("商品类目", "中", "销售额Top10商品的销售额合计", """
SELECT ROUND(SUM(t.total_gmv), 2) AS top10_gmv
  FROM (SELECT pr.product_id, SUM(i.total_amount) AS total_gmv
          FROM fact_order_items i
          JOIN fact_orders o ON o.order_id = i.order_id
          JOIN dim_product pr ON pr.product_id = i.product_id
         WHERE o.order_status IN (1, 2, 3, 5)
         GROUP BY pr.product_id
         ORDER BY total_gmv DESC
         LIMIT 10) t""")

    # ---------- S 店铺与结算（目标 30） ----------
    add("店铺结算", "中", "各店铺的GMV", """
SELECT s.store_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_store s ON s.store_id = o.store_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY s.store_id, s.store_name
 ORDER BY gmv DESC""")
    add("店铺结算", "中", "各店铺的订单量", """
SELECT s.store_name, COUNT(DISTINCT o.order_id) AS order_cnt
  FROM fact_orders o
  JOIN dim_store s ON s.store_id = o.store_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY s.store_id, s.store_name
 ORDER BY order_cnt DESC""")
    for name, pid in PLAT:  # 4 每平台Top1店铺
        add("店铺结算", "中", f"{name}上GMV最高的店铺", f"""
SELECT s.store_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_store s ON s.store_id = o.store_id
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = {pid}
 GROUP BY s.store_id, s.store_name
 ORDER BY gmv DESC
 LIMIT 1""")
    add("店铺结算", "中", "各店铺类型的GMV（自营/旗舰/专营）", """
SELECT CASE s.store_type WHEN 1 THEN '自营店' WHEN 2 THEN '旗舰店' WHEN 3 THEN '专营店' END AS store_type_name,
       ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_store s ON s.store_id = o.store_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY s.store_type
 ORDER BY gmv DESC""")
    add("店铺结算", "易", "各类型店铺分别有多少家", """
SELECT CASE store_type WHEN 1 THEN '自营店' WHEN 2 THEN '旗舰店' WHEN 3 THEN '专营店' END AS store_type_name,
       COUNT(*) AS store_cnt
  FROM dim_store
 GROUP BY store_type
 ORDER BY store_cnt DESC""")
    add("店铺结算", "中", "旗舰店的GMV是多少", """
SELECT ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_store s ON s.store_id = o.store_id
 WHERE o.order_status IN (1, 2, 3, 5) AND s.store_type = 2""")
    add("店铺结算", "易", "平台佣金总额是多少", """
SELECT ROUND(SUM(commission_amount), 2) AS commission_total FROM fact_settlement""")
    add("店铺结算", "易", "结算净额总额是多少", """
SELECT ROUND(SUM(settlement_amount), 2) AS settlement_net_total FROM fact_settlement""")
    add("店铺结算", "易", "退款金额总额是多少", """
SELECT ROUND(SUM(refund_amount), 2) AS refund_total FROM fact_settlement""")
    add("店铺结算", "中", "待结算（结算状态0）的金额有多少", """
SELECT ROUND(SUM(gross_amount), 2) AS pending_amount
  FROM fact_settlement
 WHERE settlement_status = 0""")
    add("店铺结算", "中", "已结算（结算状态1）有多少笔", """
SELECT COUNT(*) AS settled_cnt FROM fact_settlement WHERE settlement_status = 1""")
    add("店铺结算", "中", "被扣回（结算状态2）的金额有多少", """
SELECT ROUND(SUM(gross_amount), 2) AS clawback_amount
  FROM fact_settlement
 WHERE settlement_status = 2""")
    add("店铺结算", "难", "结算净额为负的订单有多少笔", """
SELECT COUNT(*) AS negative_net_cnt
  FROM fact_settlement
 WHERE settlement_amount < 0""")
    add("店铺结算", "难", "保证金金额最高的店铺是哪家", """
SELECT store_name, deposit_amount
  FROM dim_store
 ORDER BY deposit_amount DESC
 LIMIT 1""")
    add("店铺结算", "易", "所有店铺的保证金合计是多少", """
SELECT ROUND(SUM(deposit_amount), 2) AS deposit_total FROM dim_store""")
    add("店铺结算", "中", "店铺的平均结算账期是多少天", """
SELECT ROUND(AVG(settlement_cycle_days), 2) AS avg_cycle_days FROM dim_store""")
    add("店铺结算", "中", "结算账期最短（打款最快）的店铺是哪家", """
SELECT store_name, settlement_cycle_days
  FROM dim_store
 ORDER BY settlement_cycle_days ASC
 LIMIT 1""")
    add("店铺结算", "中", "按计划结算日期统计每月计划结算金额", """
SELECT DATE_FORMAT(settle_date, '%Y-%m') AS settle_month,
       ROUND(SUM(settlement_amount), 2) AS settlement_net
  FROM fact_settlement
 GROUP BY settle_month
 ORDER BY settle_month ASC""")
    add("店铺结算", "中", "2026年每月计划结算的结算基数", """
SELECT DATE_FORMAT(settle_date, '%Y-%m') AS settle_month,
       ROUND(SUM(gross_amount), 2) AS gross_total
  FROM fact_settlement
 WHERE settle_date >= '2026-01-01' AND settle_date < '2027-01-01'
 GROUP BY settle_month
 ORDER BY settle_month ASC""")
    add("店铺结算", "中", "各店铺的结算净额", """
SELECT s.store_name, ROUND(SUM(t.settlement_amount), 2) AS settlement_net
  FROM fact_settlement t
  JOIN dim_store s ON s.store_id = t.store_id
 GROUP BY s.store_id, s.store_name
 ORDER BY settlement_net DESC""")
    add("店铺结算", "中", "各店铺被收取的佣金", """
SELECT s.store_name, ROUND(SUM(t.commission_amount), 2) AS commission_total
  FROM fact_settlement t
  JOIN dim_store s ON s.store_id = t.store_id
 GROUP BY s.store_id, s.store_name
 ORDER BY commission_total DESC""")
    add("店铺结算", "易", "营业中的店铺有多少家", """
SELECT COUNT(*) AS open_store_cnt FROM dim_store WHERE status = 1""")
    add("店铺结算", "易", "已关闭的店铺有多少家", """
SELECT COUNT(*) AS closed_store_cnt FROM dim_store WHERE status = 0""")
    add("店铺结算", "中", "2025年以后开店的店铺有哪些", """
SELECT store_name, open_date
  FROM dim_store
 WHERE open_date >= '2025-01-01'
 ORDER BY open_date ASC""")
    add("店铺结算", "中", "结算状态的笔数分布", """
SELECT settlement_status, COUNT(*) AS settlement_cnt
  FROM fact_settlement
 GROUP BY settlement_status
 ORDER BY settlement_status ASC""")
    add("店铺结算", "易", "GMV最高的店铺是哪家", """
SELECT s.store_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_store s ON s.store_id = o.store_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY s.store_id, s.store_name
 ORDER BY gmv DESC
 LIMIT 1""")
    add("店铺结算", "易", "GMV最低的店铺是哪家", """
SELECT s.store_name, ROUND(SUM(o.payment_amount), 2) AS gmv
  FROM fact_orders o
  JOIN dim_store s ON s.store_id = o.store_id
 WHERE o.order_status IN (1, 2, 3, 5)
 GROUP BY s.store_id, s.store_name
 ORDER BY gmv ASC
 LIMIT 1""")
    add("商品类目", "中", "淘宝上销售额最高的商品", """SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = 1
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 1""")
    add("商品类目", "中", "京东上销售额最高的商品", """SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = 2
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 1""")
    add("商品类目", "中", "拼多多上销售额最高的商品", """SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = 3
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 1""")
    add("商品类目", "中", "抖音上销售额最高的商品", """SELECT pr.product_name, ROUND(SUM(i.total_amount), 2) AS total_gmv
  FROM fact_order_items i
  JOIN fact_orders o ON o.order_id = i.order_id
  JOIN dim_product pr ON pr.product_id = i.product_id
 WHERE o.order_status IN (1, 2, 3, 5) AND o.platform_id = 4
 GROUP BY pr.product_id, pr.product_name
 ORDER BY total_gmv DESC
 LIMIT 1""")
