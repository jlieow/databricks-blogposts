# Parameterized Calculations in Databricks AI/BI Dashboards and Metric Views

Companion code for the Databricks blog post:
**"Implementing Parameterized Calculations in Databricks AI/BI Dashboards and Metric Views"**
> Link to be added once published on databricks.com

Authors: Jerome Lieow, Claire Douay

---

## What's here

The full example from the blog post, ready to deploy with either Declarative Automation Bundles or Terraform. Both create the same objects, using the `samples.bakehouse` data available on every Databricks workspace, so no data needs to be loaded.

| Folder | Deploys with | Details |
|---|---|---|
| [`dab/`](dab) | Declarative Automation Bundles (Databricks CLI) | [dab/README.md](dab/README.md) |
| [`terraform/`](terraform) | Terraform | [terraform/README.md](terraform/README.md) |

Each deployment creates:

- A schema for the metric views
- A setup job that creates two metric views on `samples.bakehouse`:
  - `sales_metric_view`, with Transaction Count, Total Revenue and Avg Order Value as measures
  - `sales_metric_view_params`, which adds a `metric_choice` parameter and a `Selected Metric` measure that switches between the three
- An AI/BI dashboard with two tabs:
  - **Can we parameter?**: a single chart switches metric through a dashboard query parameter and a `CASE` in the dashboard SQL, driven by the "Can we parameter?" Filter
  - **Metric View Parameter**: the same layout, with the `CASE` moved inside `sales_metric_view_params`, driven by the "Metric View Parameter" Filter

Both tabs place the dynamic chart next to single-metric benchmark charts from `sales_metric_view`, so you can check that each selection matches the governed definitions.

---

## Prerequisites

- A Databricks workspace with access to `samples.bakehouse` (Databricks Free Edition works)
- A SQL warehouse. Both folders look one up by the name `Serverless Starter Warehouse`, which exists on every Free Edition workspace; override it to use another warehouse.
- Databricks Runtime 18.2 or above on the warehouse for the Metric View Parameter tab, because it queries a metric view that defines parameters
- The [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html) configured with a profile, plus [Terraform](https://developer.hashicorp.com/terraform/install) if you deploy with Terraform

---

## How to run

**Declarative Automation Bundles**, from `dab/`:

```bash
databricks bundle deploy -p <profile>
databricks bundle run setup_metric_views -p <profile>
```

The default `dev` target uses development mode, so each user gets their own `[dev <you>]` dashboard and a `dev_<you>_bakehouse_views` schema. Remove everything with `databricks bundle destroy -p <profile>`.

**Terraform**, from `terraform/`:

```bash
terraform init
terraform apply -var="databricks_profile=<profile>"
```

This creates a `bakehouse_views` schema in the `main` catalog and runs the setup job as part of the apply. Remove everything with `terraform destroy -var="databricks_profile=<profile>"`.

The two can run side by side in one workspace, because development mode gives the bundle's schema a `dev_<you>_` prefix. The Terraform copy always uses `bakehouse_views`, so deploy it only once per catalog, or pass `-var="catalog=<another catalog>"`.
