import os
import tempfile

from fastapi.testclient import TestClient
from backend.main import app
from backend.engine import parse_csv, enrich, demo_rows, export_csv, similarity

client = TestClient(app)


def test_demo_and_outlier():
    assert client.post("/api/demo").json()["inserted"] == 192
    assert client.post("/api/demo").json()["inserted"] == 0
    assert client.get("/api/summary").json()["products"] == 4
    assert client.get("/api/observations?outliers=true").json()["count"] >= 1


def test_invalid_import_atomic():
    before = client.get("/api/summary").json()["observations"]
    assert (
        client.post(
            "/api/import",
            json={
                "csv": "product,supplier,price,unit,date,source\nx,y,nan,u,2026-01-01,s"
            },
        ).status_code
        == 422
    )
    assert client.get("/api/summary").json()["observations"] == before


def test_csv_formula_escape():
    rows = demo_rows()[:1]
    rows[0]["supplier"] = '=HYPERLINK("evil")'
    assert "'=HYPERLINK" in export_csv(rows)


def test_semantic_dictionary():
    assert similarity("laptop", "Notebook 16 GB") > 0.2


def test_authorization(monkeypatch):
    monkeypatch.setenv("API_KEY", "test-only")
    assert client.get("/api/summary").status_code == 401
    assert (
        client.get("/api/summary", headers={"X-API-Key": "test-only"}).status_code
        == 200
    )


def test_assistant_grounded():
    client.post("/api/demo")
    result = client.post(
        "/api/assistant", json={"question": "menor preço notebook"}
    ).json()
    assert result["sources"] and "R$" in result["answer"]


def test_reject_other_currency():
    assert (
        client.post(
            "/api/import",
            json={
                "csv": "product,supplier,price,unit,date,source,currency\nx,y,10,unidade,2026-01-01,synthetic,USD"
            },
        ).status_code
        == 422
    )


def test_units_not_combined():
    base = demo_rows()[:1][0]
    result = enrich([base, base | {"unit": "pacote", "price": base["price"] * 10}])
    assert all(r["deviation_pct"] == 0 for r in result)


def test_incomplete_csv_row():
    assert (
        client.post(
            "/api/import",
            json={
                "csv": "product,supplier,price,unit,date,source\nx,y,10,u,2026-01-01"
            },
        ).status_code
        == 422
    )
