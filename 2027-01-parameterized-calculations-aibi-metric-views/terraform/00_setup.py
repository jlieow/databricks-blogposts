# Databricks notebook source
# This notebook creates a metric view on the samples.bakehouse data.
# No data copying needed — we just create a metric view in a user-owned
# schema that references the shared samples.bakehouse tables.

# Target: ${catalog}.bakehouse_views

# COMMAND ----------

from databricks.sdk import WorkspaceClient

TARGET_CATALOG = "${catalog}"
TARGET_SCHEMA = "bakehouse_views"

w = WorkspaceClient()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Find a SQL warehouse

# COMMAND ----------

warehouses = w.warehouses.list()
warehouse_id = None
for wh in warehouses:
    if wh.state and wh.state.value == "RUNNING":
        warehouse_id = wh.id
        break

if warehouse_id is None:
    warehouses = list(w.warehouses.list())
    if warehouses:
        warehouse_id = warehouses[0].id

assert warehouse_id, "No SQL warehouse found to execute metric view DDL"
print(f"Using warehouse: {warehouse_id}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Create metric view on bakehouse sales data

# COMMAND ----------

# Drop existing metric view if present
drop_stmt = f"DROP VIEW IF EXISTS {TARGET_CATALOG}.{TARGET_SCHEMA}.sales_metric_view"
print(f"Executing: {drop_stmt}")
w.statement_execution.execute_statement(
    warehouse_id=warehouse_id,
    statement=drop_stmt,
    wait_timeout="30s",
)

# COMMAND ----------

create_stmt = f"""CREATE OR REPLACE VIEW {TARGET_CATALOG}.{TARGET_SCHEMA}.sales_metric_view
WITH METRICS
LANGUAGE YAML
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
$$"""

print(f"Creating metric view...")
result = w.statement_execution.execute_statement(
    warehouse_id=warehouse_id,
    statement=create_stmt,
    wait_timeout="30s",
)
print(f"Result status: {result.status}")
if result.status and result.status.error:
    raise Exception(f"Failed to create metric view: {result.status.error}")
print("Metric view created successfully.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation

# COMMAND ----------

print(f"Checking metric view via Statement Execution API...")
mv_result = w.statement_execution.execute_statement(
    warehouse_id=warehouse_id,
    statement=f"DESCRIBE TABLE EXTENDED {TARGET_CATALOG}.{TARGET_SCHEMA}.sales_metric_view AS JSON",
    wait_timeout="30s",
)
if mv_result.status and mv_result.status.error:
    print(f"  {TARGET_CATALOG}.{TARGET_SCHEMA}.sales_metric_view: ERROR - {mv_result.status.error}")
else:
    print(f"  {TARGET_CATALOG}.{TARGET_SCHEMA}.sales_metric_view: OK")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Governed variant: a metric view PARAMETER picks the metric
# MAGIC
# MAGIC The pages above answer "can we do dynamic calculations?" with a dashboard
# MAGIC `:parameter` + `CASE` living in the dashboard SQL. This second view answers
# MAGIC the same question by moving the `CASE` INTO the metric view, behind a
# MAGIC `metric_choice` parameter. The "which metric" logic is then defined once and
# MAGIC reused by any dashboard, notebook, or Genie space that calls the view.
# MAGIC
# MAGIC Two YAML notes:
# MAGIC - a parameter's type field is `data_type`, not `type`;
# MAGIC - a STRING default must be a SQL constant, so the literal is SQL-quoted
# MAGIC   inside the YAML scalar (`default: "'Total Revenue'"`).
# MAGIC
# MAGIC Querying a view that DEFINES parameters requires Databricks Runtime 18.2+,
# MAGIC so it lives in its own view; the pages above keep working on any runtime.

# COMMAND ----------

PARAM_VIEW = f"{TARGET_CATALOG}.{TARGET_SCHEMA}.sales_metric_view_params"

drop_param_stmt = f"DROP VIEW IF EXISTS {PARAM_VIEW}"
print(f"Executing: {drop_param_stmt}")
w.statement_execution.execute_statement(
    warehouse_id=warehouse_id,
    statement=drop_param_stmt,
    wait_timeout="30s",
)

# COMMAND ----------

create_param_stmt = f"""CREATE OR REPLACE VIEW {PARAM_VIEW}
WITH METRICS
LANGUAGE YAML
COMMENT 'Metric view whose metric_choice parameter selects which metric to compute. Governed variant of the dashboard :param + CASE approach.'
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
$$"""

print("Creating parameterized metric view...")
param_result = w.statement_execution.execute_statement(
    warehouse_id=warehouse_id,
    statement=create_param_stmt,
    wait_timeout="30s",
)
if param_result.status and param_result.status.error:
    raise Exception(f"Failed to create parameterized metric view: {param_result.status.error}")
print(f"Created {PARAM_VIEW}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation: the parameterized view returns a different metric per choice

# COMMAND ----------

for choice in ["Total Revenue", "Transaction Count", "Avg Order Value"]:
    res = w.statement_execution.execute_statement(
        warehouse_id=warehouse_id,
        statement=f"""SELECT Product, MEASURE(`Selected Metric`) AS selected
                      FROM {PARAM_VIEW}(metric_choice => '{choice}')
                      GROUP BY Product
                      ORDER BY selected DESC
                      LIMIT 3""",
        wait_timeout="30s",
    )
    if res.status and res.status.error:
        raise Exception(f"Query metric_choice={choice} failed: {res.status.error}")
    print(f"\nmetric_choice => '{choice}', by product (top 3):")
    for row in (res.result.data_array or []):
        print(f"  {row[0]:<25} {float(row[1]):,.2f}")

print("\nParameterized metric view created and validated successfully.")
