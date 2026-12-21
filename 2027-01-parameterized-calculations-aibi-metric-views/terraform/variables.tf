variable "databricks_profile" {
  description = "Databricks CLI profile name (from ~/.databrickscfg)"
  type        = string
  default     = "DEFAULT"
}

variable "catalog" {
  description = "Catalog to create the metric views schema in"
  type        = string
  default     = "main"
}

variable "sql_warehouse_name" {
  description = "Name of the SQL warehouse to use"
  type        = string
  default     = "Serverless Starter Warehouse"
}
