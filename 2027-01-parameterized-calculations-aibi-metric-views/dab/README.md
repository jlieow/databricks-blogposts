# Bakehouse Parameterised Calculations Dashboard (Declarative Automation Bundles)

Deploys the parameterised calculations dashboard example from the blog post as a Declarative Automation Bundle, using the `samples.bakehouse` data available on every Databricks workspace. The [`../terraform`](../terraform) folder deploys the same example with Terraform.

## What gets created

- A schema in your catalog for the metric views. In the default `dev` target it is named `dev_<you>_bakehouse_views`.
- A job that runs [`src/00_setup.sql`](src/00_setup.sql) on the SQL warehouse to create two metric views on `samples.bakehouse` tables:
  - `sales_metric_view`, with Transaction Count, Total Revenue and Avg Order Value as measures
  - `sales_metric_view_params`, which adds a `metric_choice` parameter and a `Selected Metric` measure that switches between the three
- A dashboard, `[dev <you>] Bakehouse Param Calcs Demo`, with two tabs:
  - **Can we parameter?**: the metric is picked by a dashboard query parameter and a `CASE` in the dashboard SQL, driven by the "Can we parameter?" Filter
  - **Metric View Parameter**: the same layout, but the `CASE` lives in `sales_metric_view_params`, driven by the "Metric View Parameter" Filter

## Prerequisites

- [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html) installed and configured with a profile
- A Databricks workspace with access to `samples.bakehouse`
- A SQL warehouse named `Serverless Starter Warehouse` (present on every Free Edition workspace). The Metric View Parameter tab needs Databricks Runtime 18.2+, because it queries a metric view that defines parameters.

## Layout

```
dab/
├── databricks.yml                              # variables + dev target
├── resources/
│   ├── setup.yml                               # schema + setup_metric_views job
│   └── bakehouse_param_calcs.dashboard.yml     # dashboard resource, incl. dataset_catalog / dataset_schema
└── src/
    ├── 00_setup.sql                            # creates both metric views, then checks they agree
    └── bakehouse_param_calcs.lvdash.json       # serialized dashboard; queries use unqualified view names
```

## Deploy

From this folder:

```bash
databricks bundle deploy -p <profile>
databricks bundle run setup_metric_views -p <profile>
```

`deploy` creates the schema, job and dashboard. `run` creates the metric views; the dashboard shows errors until it has run once. The last statement in the setup SQL compares Transaction Count from both metric views for every product and fails the job if they differ.

Then open the dashboard:

```bash
databricks bundle open bakehouse_param_calcs -p <profile>
```

By default the schema goes in the `main` catalog and the warehouse is looked up by the name `Serverless Starter Warehouse`. Override either:

```bash
databricks bundle deploy -p <profile> --var="catalog=my_catalog"
databricks bundle deploy -p <profile> --var="warehouse_id=<warehouse id>"
```

Pass the same `--var` to `bundle run` and `bundle destroy`.

## How the dashboard finds the metric views

The dashboard queries use unqualified names, for example `FROM sales_metric_view`. The dashboard resource sets the default catalog and schema for every dataset:

```yaml
dataset_catalog: ${resources.schemas.bakehouse_views.catalog_name}
dataset_schema: ${resources.schemas.bakehouse_views.name}
```

Development mode adds the `dev_<you>_` prefix to the schema name, so these use the schema resource's real name rather than a plain variable. Writing a fully qualified name such as `main.bakehouse_views.sales_metric_view` in a query would bypass this.

## Editing the dashboard in the UI

After changing the deployed dashboard in the UI, pull the changes back into `src/`:

```bash
databricks bundle generate dashboard --resource bakehouse_param_calcs --force -p <profile>
```

## Tear down

```bash
databricks bundle destroy -p <profile>
```

This removes the dashboard, job and schema, including the two metric views the job created inside it.
