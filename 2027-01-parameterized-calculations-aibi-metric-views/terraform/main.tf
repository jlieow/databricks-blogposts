terraform {
  required_providers {
    databricks = {
      source = "databricks/databricks"
    }
  }
}

provider "databricks" {
  profile = var.databricks_profile
}

data "databricks_current_user" "me" {}

data "databricks_sql_warehouse" "warehouse" {
  name = var.sql_warehouse_name
}

resource "databricks_schema" "bakehouse_views" {
  catalog_name  = var.catalog
  name          = "bakehouse_views"
  comment       = "Metric views on samples.bakehouse data. Managed by Terraform."
  force_destroy = true
}

resource "databricks_directory" "dir" {
  path             = "${data.databricks_current_user.me.home}/bakehouse_param_calcs"
  delete_recursive = true
}

resource "databricks_notebook" "setup" {
  content_base64 = base64encode(templatefile("00_setup.py",
    {
      catalog = var.catalog
    }
  ))
  path     = "${databricks_directory.dir.path}/00_setup"
  language = "PYTHON"
}

resource "databricks_job" "setup" {
  depends_on = [
    databricks_schema.bakehouse_views,
  ]

  name        = "bakehouse_param_calcs_setup"
  description = "Creates metric views on samples.bakehouse data."

  task {
    task_key = "setup"

    notebook_task {
      notebook_path = databricks_notebook.setup.path
    }
  }
}

resource "terraform_data" "run_setup" {
  depends_on = [
    databricks_notebook.setup
  ]

  triggers_replace = [
    filebase64("00_setup.py")
  ]

  provisioner "local-exec" {
    command = "databricks jobs run-now ${databricks_job.setup.id} --profile ${var.databricks_profile}"
  }
}

resource "databricks_dashboard" "dashboard" {
  depends_on = [
    terraform_data.run_setup
  ]

  display_name         = "Bakehouse Param Calcs Demo"
  warehouse_id         = data.databricks_sql_warehouse.warehouse.id
  serialized_dashboard = templatefile("dashboard.lvdash.json",
    {
      catalog = var.catalog
    }
  )
  embed_credentials = false
  parent_path       = databricks_directory.dir.path
}
