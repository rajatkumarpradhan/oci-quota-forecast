# oci-quota-forecast

Forecasts when a compartment will hit a service quota, from a daily usage CSV.
Fits a line through the series, reports days remaining at the long-run rate and
at the recent rate, and turns that into a severity so a quota request goes in
weeks before the limit, not after a deployment fails. Ships with the Terraform
for the quota policy the forecast is measured against.

## What is in here

```
quota_forecast/forecast.py                     CSV parse, slope, forecast, CLI
samples/usage.csv                              simulated 14 day usage series
tests/test_forecast.py                         28 unittest cases
terraform/modules/quota/                       quota policy from a statement list
terraform/environments/dev/                    dev wiring and providers
terraform/environments/dev/tests/              terraform test asserting the quota shape
docs/forecast-model.md                         rates, severities and why a band
.github/workflows/ci.yml                       CI: terraform + python 3.10/3.11/3.12
```

## Running it

```bash
python3 -m unittest discover -s tests -v
python3 -m quota_forecast.forecast samples/usage.csv 2000   # exit 1 when a request is due
```

CSV input is two columns, `date,used_units`, one row per day. The CLI prints
the severity, the current usage, both rates and both day counts.

```bash
cd terraform/environments/dev
terraform init -backend=false
terraform validate
terraform test
```

For a real plan, copy `terraform.tfvars.example` to `terraform.tfvars`, fill in
your own OCIDs, and provide credentials through the provider's environment
variables. `terraform.tfvars` is gitignored.

## How severity is decided

Critical when usage is already at or over the quota, or when the soonest day
count is under 7; high under 30 days; medium under 90 days; low beyond that; none
when usage is flat or falling. Fewer than three points is medium, because the
tool will not pretend to forecast from two days. Full table in
`docs/forecast-model.md`.

## Design notes

- `days_to_limit` is `null` when the slope is zero or negative, and the
  severity falls back to `none` rather than inventing a date.
- The recent rate is computed over the last 7 points so a jump shows up even
  when the long-run line stays calm; severity uses whichever is sooner.
- The Terraform module validates a non-empty statement list and the tests
  assert every statement is compartment-scoped.

## Deployment status

**Not deployed.** Nothing here has been applied to a real tenancy. The
Terraform is validated and asserted with a mocked provider; the forecast tool
and its tests run locally and in CI. No quota was created or changed, no
tenancy credentials are included, and nothing here is usage data from a live
tenancy. `samples/usage.csv` is a hand-written, simulated series.

## Tests

- Python: 28 unittest cases covering CSV parsing, slope maths, day counts,
  every severity branch, malformed input and the sample series.
- Terraform: 2 `terraform test` runs (an apply with 3 assertions and a plan
  expecting the empty-statement validation to fail).

## License

MIT
