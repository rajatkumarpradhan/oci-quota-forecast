variable "compartment_ocid" {
  type = string
}

variable "name" {
  type    = string
  default = "compute-cap"
}

variable "statements" {
  type        = list(string)
  description = "Quota policy statements, one per line of the OCI quota language."

  validation {
    condition     = length(var.statements) > 0
    error_message = "Provide at least one quota statement."
  }
}

variable "warning_days" {
  type    = number
  default = 30

  validation {
    condition     = var.warning_days > 0 && var.warning_days <= 180
    error_message = "warning_days must be between 1 and 180."
  }
}
