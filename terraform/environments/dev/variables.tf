variable "tenancy_ocid" {
  type = string
}

variable "region" {
  type    = string
  default = "ap-mumbai-1"
}

variable "compartment_ocid" {
  type = string
}

variable "statements" {
  type = list(string)
  default = [
    "set compute-core quota standard-core to 40 in compartment app-prod",
    "set compute-core quota dense-io to 10 in compartment app-prod",
  ]

  validation {
    condition     = length(var.statements) > 0
    error_message = "Provide at least one quota statement."
  }
}

variable "warning_days" {
  type    = number
  default = 30
}
