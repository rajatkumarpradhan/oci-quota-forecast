resource "oci_limits_quota" "this" {
  compartment_id = var.compartment_ocid
  name           = var.name
  description    = "Quota enforced for the forecast in this repository"
  statements     = var.statements

  freeform_tags = {
    project = "oci-quota-forecast"
  }
}
