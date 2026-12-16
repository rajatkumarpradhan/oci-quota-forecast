# Forecast model

The tool fits a straight line through the daily usage series and reports when
the fitted rate reaches the quota. That is deliberately simple, and the output
says so: two rates, two day counts, one severity.

| Field | Meaning |
| --- | --- |
| `slope_per_day` | least-squares slope over the whole series |
| `recent_slope_per_day` | slope over the last 7 points, so a recent jump is visible |
| `days_to_limit` | days until the quota at the whole-series rate, `null` when usage is flat or falling |
| `days_to_limit_at_recent_rate` | the same at the recent rate |

Severity uses the soonest of the two day counts:

| Soonest | Severity |
| --- | --- |
| already at or over the quota, or quota <= 0 | critical |
| under 7 days | critical |
| under 30 days | high |
| under 90 days | medium |
| otherwise | low |
| never, with enough history | none |
| fewer than 3 points | medium, because there is not enough history to say |

## Why a band instead of a number

Daily usage is noisy. A single extrapolated number reads like a promise, so the
output always pairs the long-run rate with the recent one and lets the reviewer
see when they disagree. `needs_quota_request` is true for critical, high and
medium, which is the signal to open a quota request rather than wait.

## Terraform side

`terraform/modules/quota` creates the quota policy the forecast is measured
against and outputs the statement list plus the warning window, with validation
that rejects an empty statement list. A test asserts the statements are
compartment-scoped and the window is the expected 30 days.
