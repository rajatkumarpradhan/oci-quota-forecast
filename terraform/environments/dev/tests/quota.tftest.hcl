mock_provider "oci" {}

variables {
  tenancy_ocid     = "ocid1.tenancy.oc1..tftestplaceholder"
  compartment_ocid = "ocid1.compartment.oc1..tftestplaceholder"
}

run "quota_statements_are_compartment_scoped" {
  command = apply

  assert {
    condition     = output.review_surface.statement_count == 2
    error_message = "Expected the two shipped quota statements."
  }

  assert {
    condition     = output.review_surface.every_scoped
    error_message = "Every quota statement must name a compartment."
  }

  assert {
    condition     = output.review_surface.warning_days == 30
    error_message = "Expected the default 30 day warning window."
  }
}

run "rejects_an_empty_statement_list" {
  command = plan

  variables {
    statements = []
  }

  expect_failures = [var.statements]
}
