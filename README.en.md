# Meridian · Market Intelligence AI

![Banner](docs/portfolio-banner.svg)

Independent engineering portfolio project built with AI assistance. A working local price-observation platform, with FastAPI, SQLite and a React/TypeScript interface. No institutional, customer or private supplier data is included.

## Features and boundaries

Transactional CSV validation/import, reproducible 192-row synthetic dataset (seed 42), product normalization, lexical trigram similarity with explicit synonyms, supplier filters, historical medians, MAD outlier detection, daily chart, source provenance, formula-safe CSV export and an evidence-based deterministic assistant. Search is **not neural semantic embedding**; the assistant is **not an LLM**.

All prices are BRL. Optional currency column defaults to BRL and other currencies are rejected. Products are compared within their declared unit. No unit conversion, tax, shipping or contract normalization is performed. Daily averages depend on product mix. Outliers are descriptive signals, not proof of misconduct or purchase advice.

## Run locally

Requires Python 3.12 and Node 22.12+.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock.txt
cd frontend
npm ci
npm run build
cd ..
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8105
```

Windows: create environment with `py -3.12 -m venv .venv`, then use `.venv\Scripts\python.exe`. Visit http://127.0.0.1:8105 and load the clearly labelled synthetic demonstration. OpenAPI at `/docs`. Optional `docker compose up --build` binds only to localhost; Docker was unavailable in the validation environment, so container execution is not claimed as tested.

CSV fields: `product,supplier,price,unit,date,source` and optional `currency`. Dates are ISO, prices finite positive decimal values. Maximum 10,000 rows / 2 million characters. Supply only licensed/authorized sources and record provenance and license in `source`; ownership is not automatically verified.

## Configuration and quality

`API_KEY` enables an `X-API-Key` header; UI keeps the entered key only in memory. Empty key means unauthenticated **local** mode. `DATABASE_PATH` isolates persistence. Export variables explicitly; `.env.example` is a template, not automatically loaded by Python. `ALLOWED_HOSTS` controls accepted hosts when reverse-proxied.

```bash
python -m pytest -q
python benchmark.py
```

See [measured validation](docs/validation.md) and [architecture](docs/architecture.md). SQL is parameterized, upload bodies bounded, export formulas neutralized, and request timing logged as JSON. SQLite schema v1 is initialized idempotently. There is no tenant isolation or account management.

This release intentionally uses a small, reproducible local stack; no PostgreSQL, paid API, neural embedding model or external ETL connector is claimed. In-memory analytics are unsuitable for very large datasets. Full backend hosting has not been configured. MIT code license; original synthetic observations CC0. No paid services provisioned.


## Demonstração visual / Visual demonstration

![Recorded local API results, rendered offline](docs/site/demo.gif)

Visualização offline de chamadas reais à API local, não captura de tela nem backend público. / Offline rendering of recorded local API calls, not a frontend screenshot or hosted backend. See [coordinator review](docs/coordinator-review.md).
