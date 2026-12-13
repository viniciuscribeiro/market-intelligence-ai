# Validation evidence — 2026-12-12

Executed on Windows, Python 3.12.10, Node 26.13.1. Original tests verify idempotent seeding, invalid import atomicity, formula-safe export, synonym matching, API-key authorization and grounded assistant responses. HTTP guard checks are included in the suite. Build executes TypeScript checking and Vite production compilation.

Final local suite after refinement: **12 passed**, 0 failures (one httpx/Starlette deprecation warning). Tests added for currency rejection, unit isolation and incomplete CSV rows. Frontend: build passed; npm audit reported 0 vulnerabilities. Raw evidence: [test-results.txt](test-results.txt), [build-results.txt](build-results.txt). Subsequent root QA may add cases; its later reports supersede this count.

Measured [benchmark.json](benchmark.json): 100 sequential TestClient searches over 192 synthetic records, median **15.38 ms**, p95 **16.93 ms**, **64.03 requests/s**. Includes application, SQLite and TestClient overhead, excludes real network transport. Machine load and hardware affect results. Reproduce with `python benchmark.py`; no production capacity claim.

Corrections: updated vulnerable dependency baseline; rejected non-BRL currency; confined assistant comparisons to declared unit; escaped spreadsheet formula prefixes; enforced body and Host limits through shared middleware. No paid resources used.

Docker runtime unavailable. No external/public data connector, neural embeddings, production load test or live public backend validated. Browser evidence is recorded separately by mission-level QA. This file does not claim a browser check before it occurs.


Independent review regressions: oversized CSV fields now return 422 with no partial import; SQLite connections explicitly commit/rollback and close on both success and exceptions. Tests use isolated temporary databases.
