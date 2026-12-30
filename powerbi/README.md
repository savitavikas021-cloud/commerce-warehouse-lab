# Power BI integration
Use **Get Data > Text/CSV** to import `output/fact_order.csv` and `output/dim_product.csv`. In Power Query, set order_date to Date, product_id/order_id/category to Text, and units/price/cost cents to Whole Number. Use a single-direction one-to-many relationship from dim_product[product_id] to fact_order[product_id]. Create each measure in measures.dax separately. Format currency and percentage appropriately.

Suggested report: Revenue, Gross Profit, Gross Margin and Units KPI cards; monthly trend by order_date; category margin bar; date and category slicers. Compare totals against monthly_commerce.csv. Margin is weighted by revenue (not an average of row percentages) and blank when revenue is zero.

This is a recipe, not a PBIX report. Power BI Desktop/DAX execution has not been tested; the SQLite SQL and CSV export are covered by automated tests.
