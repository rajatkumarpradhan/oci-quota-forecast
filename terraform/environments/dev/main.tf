module "quota" {
  source = "../../modules/quota"

  compartment_ocid = var.compartment_ocid
  statements       = var.statements
  warning_days     = var.warning_days
}
