"""Forecast quota exhaustion from a usage history.

Given a daily usage series for one quota-limited resource and the quota limit,
fit a straight line through the series and report how many days remain before
the limit is reached. The point is to raise a quota request weeks early, not to
be a precise predictor: the output is a band (days at the fitted rate, plus the
rate implied by the last week) and a severity, not a single confident number.

Offline: reads a CSV, never calls OCI.

CSV shape:

  date,used_units
  2026-11-20,1180
  2026-11-21,1205

NOTE: the bundled sample is simulated, hand-written data, not an OCI export.
"""

import csv
import io
import sys

MIN_POINTS = 3
WINDOW = 7


def parse_series(text):
    """Parse CSV text into a list of (index, used_units). Raises ValueError."""
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ValueError("CSV has no header row")
    fields = [name.strip() for name in reader.fieldnames]
    if "used_units" not in fields:
        raise ValueError("CSV needs a used_units column")
    points = []
    for row in reader:
        raw = (row.get("used_units") or "").strip()
        if not raw:
            continue
        try:
            value = float(raw)
        except ValueError:
            raise ValueError("used_units %r is not a number" % raw)
        points.append((len(points), value))
    if not points:
        raise ValueError("CSV has no usage rows")
    return points


def slope(points):
    """Least-squares slope of used_units per day."""
    n = len(points)
    mean_x = sum(x for x, _ in points) / n
    mean_y = sum(y for _, y in points) / n
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in points)
    denominator = sum((x - mean_x) ** 2 for x, _ in points)
    if denominator == 0:
        return 0.0
    return numerator / denominator


def recent_slope(points, window=WINDOW):
    """Slope of the last `window` points, or the whole series when shorter."""
    tail = points[-window:] if len(points) > window else points
    if len(tail) < 2:
        return 0.0
    return slope([(x - tail[0][0], y) for x, y in tail])


def days_to_limit(current, rate, limit):
    """Days until usage reaches limit at rate, or None when it never will."""
    if rate <= 0:
        return None
    remaining = limit - current
    if remaining <= 0:
        return 0.0
    return remaining / rate


def forecast(points, limit):
    """Return a forecast dict for one series and its limit."""
    current = points[-1][1]
    overall = slope(points)
    recent = recent_slope(points)
    primary = days_to_limit(current, overall, limit)
    recent_days = days_to_limit(current, recent, limit)
    return {
        "points": len(points),
        "current_units": current,
        "limit_units": limit,
        "slope_per_day": round(overall, 3),
        "recent_slope_per_day": round(recent, 3),
        "days_to_limit": None if primary is None else round(primary, 1),
        "days_to_limit_at_recent_rate": None if recent_days is None else round(recent_days, 1),
    }


def severity_for(result):
    """Classify a forecast as critical, high, medium, low or none."""
    if result["limit_units"] <= 0:
        return "critical"
    if result["current_units"] >= result["limit_units"]:
        return "critical"
    if result["points"] < MIN_POINTS:
        return "medium"
    days = result["days_to_limit"]
    recent_days = result["days_to_limit_at_recent_rate"]
    horizon = [d for d in (days, recent_days) if d is not None]
    if not horizon:
        return "none"
    soonest = min(horizon)
    if soonest < 7:
        return "critical"
    if soonest < 30:
        return "high"
    if soonest < 90:
        return "medium"
    return "low"


def analyze(csv_text, limit):
    """Analyze one usage series against a limit. Returns a result dict."""
    if not isinstance(limit, (int, float)) or isinstance(limit, bool):
        return {"ok": False, "error": "limit must be a number"}
    try:
        points = parse_series(csv_text)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    result = forecast(points, float(limit))
    severity = severity_for(result)
    return {
        "ok": True,
        "severity": severity,
        "needs_quota_request": severity in ("critical", "high", "medium"),
        "forecast": result,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 2:
        print("usage: python -m quota_forecast.forecast <usage.csv> <limit-units>", file=sys.stderr)
        return 2
    with open(argv[0], "r", encoding="utf-8") as handle:
        text = handle.read()
    try:
        limit = float(argv[1])
    except ValueError:
        print("limit must be a number", file=sys.stderr)
        return 2
    result = analyze(text, limit)
    if not result["ok"]:
        print(result["error"], file=sys.stderr)
        return 2
    forecast_data = result["forecast"]
    print("severity: %s" % result["severity"])
    print("current %.0f of %.0f units, slope %.2f/day (recent %.2f/day)" % (
        forecast_data["current_units"], forecast_data["limit_units"],
        forecast_data["slope_per_day"], forecast_data["recent_slope_per_day"]))
    if forecast_data["days_to_limit"] is None:
        print("no limit reached at the fitted rate")
    else:
        print("%.1f days to the limit at the fitted rate, %.1f days at the recent rate" % (
            forecast_data["days_to_limit"], forecast_data["days_to_limit_at_recent_rate"]))
    return 0 if not result["needs_quota_request"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
