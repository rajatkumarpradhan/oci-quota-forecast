output "quota_id" {
  value = oci_limits_quota.this.id
}

output "review_surface" {
  value = {
    statement_count = length(oci_limits_quota.this.statements)
    statements      = oci_limits_quota.this.statements
    warning_days    = var.warning_days
    every_scoped    = alltrue([for s in oci_limits_quota.this.statements : can(regex(" in compartment ", s))])
  }
}
