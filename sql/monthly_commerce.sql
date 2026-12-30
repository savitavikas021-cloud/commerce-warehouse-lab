-- Revenue and cost are integer cents until the final presentation calculation.
WITH monthly AS (
  SELECT substr(f.order_date, 1, 7) AS month,
         d.category AS category,
         SUM(f.units) AS units,
         SUM(f.units * f.unit_price_cents) AS revenue_cents,
         SUM(f.units * f.unit_cost_cents) AS cost_cents
  FROM fact_order f JOIN dim_product d ON f.product_id = d.product_id
  GROUP BY 1, 2
)
SELECT month, category, units,
       revenue_cents, cost_cents,
       revenue_cents - cost_cents AS gross_profit_cents,
       CASE WHEN revenue_cents = 0 THEN NULL
            ELSE 1.0 * (revenue_cents - cost_cents) / revenue_cents END AS gross_margin
FROM monthly
ORDER BY month, category;
