"""API latency per endpoint from the backend's JSON request logs (Step 55).

    python scripts/latency_from_logs.py render-logs.txt

Each request logs one JSON line like {"msg": "request", "route": "/api/v1/jobs",
"method": "GET", "status": 200, "duration_ms": 42.1}. Lines that aren't JSON (Render adds
its own) are skipped. Prints count, p50, p95 and error share per endpoint, slowest first.
"""

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    timings: dict[str, list[float]] = defaultdict(list)
    errors: dict[str, int] = defaultdict(int)
    for line in Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace").splitlines():
        start = line.find("{")
        if start < 0:
            continue
        try:
            entry = json.loads(line[start:])
        except json.JSONDecodeError:
            continue
        if entry.get("msg") != "request" or "duration_ms" not in entry:
            continue
        key = f"{entry.get('method', '?')} {entry.get('route', '?')}"
        timings[key].append(float(entry["duration_ms"]))
        if int(entry.get("status", 200)) >= 500:
            errors[key] += 1
    if not timings:
        sys.exit("No request lines found.")
    rows = []
    for key, values in timings.items():
        p95 = (
            statistics.quantiles(values, n=20, method="inclusive")[18]
            if len(values) > 1
            else values[0]
        )
        rows.append((p95, key, len(values), statistics.median(values), errors[key]))
    print(f"{'endpoint':<60} {'n':>6} {'p50 ms':>8} {'p95 ms':>8} {'5xx':>5}")
    for p95, key, n, p50, err in sorted(rows, reverse=True):
        print(f"{key:<60} {n:>6} {p50:>8.0f} {p95:>8.0f} {err:>5}")


if __name__ == "__main__":
    main()
