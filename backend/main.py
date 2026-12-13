import csv
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path
from contextlib import contextmanager
from fastapi import FastAPI, Depends, Header, HTTPException, Query
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .engine import demo_rows, parse_csv, enrich, similarity, export_csv
from .http_guard import HttpGuard

DB = os.getenv("DATABASE_PATH", "data/market.db")
app = FastAPI(title="Market Intelligence AI", version="0.1.0")
app.add_middleware(HttpGuard, max_body_bytes=3_000_000)


@contextmanager
def db():
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    try:
        con.row_factory = sqlite3.Row
        con.execute(
            "CREATE TABLE IF NOT EXISTS observations(id INTEGER PRIMARY KEY, payload TEXT NOT NULL, batch TEXT NOT NULL)"
        )
        con.execute("PRAGMA user_version=1")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def auth(x_api_key: str = Header(default="")):
    key = os.getenv("API_KEY", "")
    if key and not secrets.compare_digest(key, x_api_key):
        raise HTTPException(401, "Invalid API key")


def all_rows():
    with db() as con:
        return [
            json.loads(r["payload"]) | {"id": r["id"]}
            for r in con.execute("SELECT * FROM observations ORDER BY id")
        ]


def insert(rows, batch):
    with db() as con:
        con.executemany(
            "INSERT INTO observations(payload,batch) VALUES (?,?)",
            [(json.dumps(r), batch) for r in rows],
        )


class Import(BaseModel):
    csv: str = Field(max_length=2_000_000, min_length=1)


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=500)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "mode": "local portfolio",
        "authentication": bool(os.getenv("API_KEY")),
    }


@app.post("/api/demo", dependencies=[Depends(auth)])
def seed():
    with db() as con:
        exists = con.execute("SELECT 1 FROM observations WHERE batch='demo'").fetchone()
    if not exists:
        insert(demo_rows(), "demo")
    return {"inserted": 0 if exists else 192, "source": "Synthetic seed 42 / CC0"}


@app.post("/api/import", dependencies=[Depends(auth)])
def import_data(body: Import):
    try:
        rows = parse_csv(body.csv)
    except (ValueError, csv.Error) as exc:
        raise HTTPException(422, str(exc))
    insert(rows, f"import-{time.time_ns()}")
    return {"inserted": len(rows)}


@app.get("/api/observations", dependencies=[Depends(auth)])
def observations(q: str = "", supplier: str = "", outliers: bool = False):
    start = time.perf_counter()
    rows = enrich(all_rows())
    if supplier:
        rows = [r for r in rows if r["supplier"] == supplier]
    if q:
        rows = sorted(
            [
                r | {"similarity": round(similarity(q, r["product"]), 3)}
                for r in rows
                if similarity(q, r["product"]) > 0.12
            ],
            key=lambda r: r["similarity"],
            reverse=True,
        )
    if outliers:
        rows = [r for r in rows if r["outlier"]]
    return {
        "rows": rows,
        "latency_ms": round((time.perf_counter() - start) * 1000, 3),
        "count": len(rows),
    }


@app.get("/api/summary", dependencies=[Depends(auth)])
def summary():
    rows = enrich(all_rows())
    products = {r["normalized"] for r in rows}
    suppliers = sorted({r["supplier"] for r in rows})
    history = []
    for day in sorted({r["date"] for r in rows}):
        prices = [r["price"] for r in rows if r["date"] == day]
        history.append({"date": day, "mean": round(sum(prices) / len(prices), 2)})
    return {
        "observations": len(rows),
        "products": len(products),
        "suppliers": suppliers,
        "outliers": sum(r["outlier"] for r in rows),
        "history": history,
        "sources": sorted({r["source"] for r in rows}),
    }


@app.get("/api/export", dependencies=[Depends(auth)])
def export():
    return Response(
        export_csv(all_rows()),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="market-report.csv"'},
    )


@app.post("/api/assistant", dependencies=[Depends(auth)])
def assistant(body: Question):
    rows = enrich(all_rows())
    matched = [r for r in rows if similarity(body.question, r["product"]) > 0.15]
    if not matched:
        return {
            "answer": "Nenhum produto correspondente. Pesquise notebook, monitor, teclado ou mouse, ou importe sua própria base.",
            "mode": "deterministic evidence assistant",
            "sources": [],
        }
    product = max(matched, key=lambda r: similarity(body.question, r["product"]))[
        "normalized"
    ]
    unit = max(matched, key=lambda r: similarity(body.question, r["product"]))["unit"]
    cohort = [r for r in rows if r["normalized"] == product and r["unit"] == unit]
    latest = max(r["date"] for r in cohort)
    current = [r for r in cohort if r["date"] == latest]
    best = min(current, key=lambda r: r["price"])
    return {
        "answer": f"Em {latest}, o menor preço observado para {best['product']} foi R$ {best['price']:.2f}, de {best['supplier']}. Mediana histórica: R$ {best['median']:.2f}. Comparação limitada à unidade {best['unit']}; não é recomendação de compra.",
        "sources": sorted({r["source"] for r in current}),
        "mode": "deterministic evidence assistant",
    }


dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
