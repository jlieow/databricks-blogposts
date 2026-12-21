# Bakehouse Parameterised Calculations Dashboard

Deploys the parameterised calculations dashboard example from the blog post using `samples.bakehouse` data available on every Databricks workspace.

## What gets created

- A schema (`bakehouse_views`) in your catalog for metric views
- A notebook that creates two metric views on `samples.bakehouse` tables:
  - `sales_metric_view`, with Transaction Count, Total Revenue and Avg Order Value as measures
  - `sales_metric_view_params`, which adds a `metric_choice` parameter and a `Selected Metric` measure that switches between the three
- A job that runs the notebook
- A dashboard with dynamic metric selection (Transaction Count, Avg Order Value, Total Revenue) and two tabs:
  - **Can we parameter?**: the metric is picked by a dashboard query parameter and a `CASE` in the dashboard SQL, driven by the "Can we parameter?" Filter
  - **Metric View Parameter**: the same layout, but the `CASE` lives in `sales_metric_view_params`, driven by the "Metric View Parameter" Filter

## Prerequisites

- [Terraform](https://developer.hashicorp.com/terraform/install) installed
- [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html) installed and configured with a profile
- A Databricks workspace with access to `samples.bakehouse`
- A SQL warehouse (the Serverless Starter Warehouse on Free Edition works). The Metric View Parameter tab needs Databricks Runtime 18.2+, because it queries a metric view that defines parameters.

## Deploy

```bash
terraform init
terraform apply
```

By default this uses the `DEFAULT` CLI profile, the `main` catalog, and the `Serverless Starter Warehouse`. Override any of these with variables:

```bash
terraform apply \
  -var="databricks_profile=MY_PROFILE" \
  -var="catalog=my_catalog" \
  -var="sql_warehouse_name=My Warehouse"
```

## Tear down

```bash
terraform destroy
```

This removes all created resources (schema, notebook, job, dashboard).
