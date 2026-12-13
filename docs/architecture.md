# Architecture / ADR 001

```mermaid
flowchart LR
  UI[React + TypeScript] --> API[FastAPI + body/host guard]
  CSV[Authorized CSV / synthetic seed 42] --> VALID[Validation + normalization]
  API --> VALID
  VALID --> DB[(SQLite schema v1)]
  DB --> ENGINE[Trigrams + synonyms / MAD / medians]
  ENGINE --> UI
  ENGINE --> REPORT[CSV / grounded deterministic answer]
```

SQLite removes service setup overhead and supports actual persistence. Each project has a distinct database and port. `backend/engine.py` contains pure ETL and statistics; `backend/main.py` handles API/persistence; `backend/http_guard.py` handles request boundaries and observability. Schema v1 uses an idempotent table creation and PRAGMA user_version; future migrations must explicitly upgrade it rather than overwrite data.

No conversion is inferred: all observations are BRL, grouping includes normalized product and exact declared unit. Assistant chooses a single matched unit, then compares that cohort. The daily aggregate intentionally includes the whole product mix and labels that limitation. Trigram vectors are lightweight lexical features; a synonym table provides limited cross-language matching without representing general semantic understanding.

Local deployment only: one process, one SQLite volume, optional shared API key. Multi-tenancy, role management, production TLS, quotas and enterprise federation are not implemented. Request data is not logged. Runtime state and secrets are excluded from Git.
