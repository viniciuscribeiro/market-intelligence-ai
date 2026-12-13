"""Run: python benchmark.py. Measures local TestClient pipeline, not network throughput."""

import os, tempfile, time, json, statistics, platform

os.environ["DATABASE_PATH"] = tempfile.mktemp(suffix=".db")
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)
client.post("/api/demo")
timings = []
for _ in range(100):
    start = time.perf_counter()
    response = client.get("/api/observations?q=notebook")
    response.raise_for_status()
    timings.append((time.perf_counter() - start) * 1000)
print(
    json.dumps(
        {
            "scope": "local TestClient, 192 synthetic rows, 100 search requests, no network",
            "python": platform.python_version(),
            "median_ms": statistics.median(timings),
            "p95_ms": sorted(timings)[94],
            "requests_per_second": 100 / (sum(timings) / 1000),
        },
        indent=2,
    )
)
