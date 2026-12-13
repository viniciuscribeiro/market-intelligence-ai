"""Independent review regression cases: parser bounds and SQLite lifetime."""

import sqlite3
import pytest
from fastapi.testclient import TestClient
from backend.main import app, db


def test_oversized_csv_field_atomic():
    client = TestClient(app)
    before = client.get("/api/summary").json()["observations"]
    content = (
        "product,supplier,price,unit,date,source\nvalid,supplier,10,unit,2026-01-01,synthetic\n"
        + "x" * 140000
        + ",supplier,10,unit,2026-01-01,synthetic"
    )
    assert client.post("/api/import", json={"csv": content}).status_code == 422
    assert client.get("/api/summary").json()["observations"] == before


def test_database_connection_closed_and_rollback():
    with db() as connection:
        before = connection.execute("SELECT COUNT(*) FROM observations").fetchone()[0]
    with pytest.raises(sqlite3.ProgrammingError):
        connection.execute("SELECT 1")
    with pytest.raises(RuntimeError):
        with db() as failed:
            failed.execute(
                "INSERT INTO observations(payload,batch) VALUES ('{}','rollback-test')"
            )
            raise RuntimeError("rollback")
    with pytest.raises(sqlite3.ProgrammingError):
        failed.execute("SELECT 1")
    with db() as checked:
        assert (
            checked.execute("SELECT COUNT(*) FROM observations").fetchone()[0] == before
        )
