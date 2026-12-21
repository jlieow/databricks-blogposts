-- Creates the two metric views the dashboard reads, in <:catalog>.<:schema>.
-- Both read the shared samples.bakehouse tables, so no data is copied.

-- 1. sales_metric_view: plain metric view with the three measures. The
--    "Can we parameter?" tab switches between them with a dashboard
--    :user_metric parameter and a CASE in the dashboard SQL.
CREATE OR REPLACE VIEW IDENTIFIER(:catalog || '.' || :schema || '.sales_metric_view')
WITH METRICS
LANGUAGE YAML
COMMENT 'Metric views on samples.bakehouse data. Created by the tableau_param_calcs_in_aibi bundle.'
AS $$
  version: 1.1

  source: samples.bakehouse.sales_transactions

  joins:
    - name: franchises
      source: samples.bakehouse.sales_franchises
      "on": source.franchiseID = franchises.franchiseID
    - name: customers
      source: samples.bakehouse.sales_customers
      "on": source.customerID = customers.customerID

  dimensions:
    - name: Product
      expr: product
      comment: Product type sold
      display_name: Product
    - name: Franchise Country
      expr: franchises.country
      comment: Country of the franchise location
      display_name: Franchise Country
    - name: Franchise Name
      expr: franchises.name
      comment: Name of the franchise
      display_name: Franchise Name
    - name: Franchise Size
      expr: franchises.size
      comment: Size category of the franchise
      display_name: Franchise Size
    - name: Payment Method
      expr: paymentMethod
      comment: Method of payment used
      display_name: Payment Method
    - name: Customer Country
      expr: customers.country
      comment: Country of the customer
      display_name: Customer Country

  measures:
    - name: Transaction Count
      expr: COUNT(DISTINCT transactionID)
      comment: Total number of distinct transactions
      display_name: Transaction Count
    - name: Total Revenue
      expr: SUM(totalPrice)
      comment: Total revenue from all transactions
      display_name: Total Revenue
    - name: Total Quantity
      expr: SUM(quantity)
      comment: Total items sold
      display_name: Total Quantity
    - name: Avg Order Value
      expr: SUM(totalPrice) / COUNT(DISTINCT transactionID)
      comment: Average revenue per transaction
      display_name: Avg Order Value
$$;

-- 2. sales_metric_view_params: the CASE lives inside the metric view, behind a
--    metric_choice parameter. The "Metric View Parameter" tab passes the filter
--    value in with FROM sales_metric_view_params(metric_choice => :metric_choice).
--    The STRING default is quoted twice: the outer quotes are YAML, the inner
--    single quotes make it a SQL string. Querying a metric view that defines
--    parameters requires Databricks Runtime 18.2+.
CREATE OR REPLACE VIEW IDENTIFIER(:catalog || '.' || :schema || '.sales_metric_view_params')
WITH METRICS
LANGUAGE YAML
COMMENT 'Metric view whose metric_choice parameter selects which metric to compute. Created by the tableau_param_calcs_in_aibi bundle.'
AS $$
  version: 1.1

  source: samples.bakehouse.sales_transactions

  joins:
    - name: franchises
      source: samples.bakehouse.sales_franchises
      "on": source.franchiseID = franchises.franchiseID

  parameters:
    - name: metric_choice
      data_type: STRING
      default: "'Total Revenue'"
      comment: Which metric to compute (Total Revenue | Transaction Count | Avg Order Value)

  dimensions:
    - name: Product
      expr: product
      comment: Product type sold
      display_name: Product
    - name: Franchise Country
      expr: franchises.country
      comment: Country of the franchise location
      display_name: Franchise Country
    - name: Payment Method
      expr: paymentMethod
      comment: Method of payment used
      display_name: Payment Method

  measures:
    - name: Selected Metric
      expr: >
        CASE metric_choice
          WHEN 'Total Revenue'     THEN SUM(source.totalPrice)
          WHEN 'Transaction Count' THEN COUNT(DISTINCT transactionID)
          WHEN 'Avg Order Value'   THEN SUM(source.totalPrice) / COUNT(DISTINCT transactionID)
        END
      comment: The metric picked by the metric_choice parameter
      display_name: Selected Metric
    - name: Total Revenue
      expr: SUM(source.totalPrice)
      comment: Total revenue from all transactions
      display_name: Total Revenue
    - name: Transaction Count
      expr: COUNT(DISTINCT transactionID)
      comment: Total number of distinct transactions
      display_name: Transaction Count
    - name: Avg Order Value
      expr: SUM(source.totalPrice) / COUNT(DISTINCT transactionID)
      comment: Average revenue per transaction
      display_name: Avg Order Value
$$;

-- 3. Check: the parameterised view returns the same Transaction Count as the
--    plain view for every product. The task fails if any product differs.
SELECT
  CASE WHEN COUNT_IF(p.selected <> v.transaction_count) = 0
    THEN 'OK: sales_metric_view_params matches sales_metric_view for ' || COUNT(*) || ' products'
    ELSE raise_error('sales_metric_view_params does not match sales_metric_view')
  END AS check_result
FROM (
  SELECT Product, MEASURE(`Selected Metric`) AS selected
  FROM IDENTIFIER(:catalog || '.' || :schema || '.sales_metric_view_params')(metric_choice => 'Transaction Count')
  GROUP BY Product
) AS p
JOIN (
  SELECT Product, MEASURE(`Transaction Count`) AS transaction_count
  FROM IDENTIFIER(:catalog || '.' || :schema || '.sales_metric_view')
  GROUP BY Product
) AS v
  ON p.Product = v.Product;
