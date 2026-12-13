"""Deterministic, explainable market data pipeline; no private source data."""

import csv
import io
import math
import re
import statistics
import unicodedata
from collections import Counter
from datetime import date, timedelta
import random

REQUIRED = {"product", "supplier", "price", "unit", "date", "source"}


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.lower())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", value))


def parse_csv(content: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(content))
    if not REQUIRED.issubset(reader.fieldnames or []):
        raise ValueError("Required columns: " + ", ".join(sorted(REQUIRED)))
    rows = []
    for i, row in enumerate(reader, 2):
        if i > 10001:
            raise ValueError("Maximum 10000 rows")
        if None in row or any(not isinstance(row.get(k), str) for k in REQUIRED):
            raise ValueError(f"Invalid CSV shape at row {i}")
        if row.get("currency", "BRL") != "BRL":
            raise ValueError(
                "Only BRL prices accepted; convert and document source before import"
            )
        try:
            price = float(row["price"])
            if not math.isfinite(price) or price <= 0 or price > 1e9:
                raise ValueError()
            day = date.fromisoformat(row["date"]).isoformat()
            if any(not row[k].strip() or len(row[k]) > 300 for k in REQUIRED):
                raise ValueError()
        except (ValueError, TypeError):
            raise ValueError(
                f"Invalid row {i}; check positive finite price, ISO date and fields"
            )
        rows.append(
            {k: row[k].strip() for k in ("product", "supplier", "unit", "source")}
            | {"price": price, "date": day, "normalized": normalize(row["product"])}
        )
    if not rows:
        raise ValueError("CSV contains no observations")
    return rows


def demo_rows() -> list[dict]:
    rng = random.Random(42)  # nosec B311: reproducible synthetic data, not cryptography
    rows = []
    for day in range(12):
        for product, baseline in [
            ("Notebook 16 GB 512 SSD", 4200),
            ("Monitor 27 IPS", 1480),
            ("Teclado mecanico USB", 320),
            ("Mouse sem fio", 115),
        ]:
            for j, supplier in enumerate(
                ["Atlas Supply", "Norte Digital", "Orion Tech", "Vetor Comercial"]
            ):
                price = round(
                    baseline * (1 + j * 0.035 + rng.uniform(-0.07, 0.07) + day * 0.002),
                    2,
                )
                if day == 11 and j == 3 and product.startswith("Notebook"):
                    price *= 2
                rows.append(
                    dict(
                        product=product,
                        normalized=normalize(product),
                        supplier=supplier,
                        price=round(price, 2),
                        unit="unidade",
                        date=(date(2026, 1, 1) + timedelta(days=day)).isoformat(),
                        source="synthetic://seed-42/CC0",
                    )
                )
    return rows


def enrich(rows: list[dict]) -> list[dict]:
    groups: dict[tuple, list[float]] = {}
    for row in rows:
        groups.setdefault((row["normalized"], row["unit"]), []).append(row["price"])
    result = []
    for row in rows:
        prices = groups[(row["normalized"], row["unit"])]
        median = statistics.median(prices)
        mad = statistics.median(abs(p - median) for p in prices)
        score = (
            abs(row["price"] - median) / (1.4826 * mad)
            if mad
            else (0 if row["price"] == median else 99)
        )
        result.append(
            row
            | {
                "median": round(median, 2),
                "deviation_pct": round((row["price"] / median - 1) * 100, 2),
                "outlier": score > 3.5,
                "robust_z": round(score, 3),
            }
        )
    return result


SYNONYMS = {
    "laptop": "notebook",
    "computador": "notebook",
    "screen": "monitor",
    "tela": "monitor",
    "keyboard": "teclado",
    "wireless": "sem fio",
}


def similarity(query: str, text: str) -> float:
    def vector(s):
        for key, value in SYNONYMS.items():
            s = s.replace(key, value)
        s = normalize(s)
        return Counter(s[i : i + 3] for i in range(max(0, len(s) - 2)))

    a, b = vector(normalize(query)), vector(text)
    norm = math.sqrt(sum(v * v for v in a.values()) * sum(v * v for v in b.values()))
    return sum(v * b[k] for k, v in a.items()) / norm if norm else 0


def export_csv(rows: list[dict]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(
        out, fieldnames=["product", "supplier", "price", "unit", "date", "source"]
    )
    writer.writeheader()
    for row in rows:
        safe = {k: row[k] for k in writer.fieldnames}
        for k, v in safe.items():
            if isinstance(v, str) and v.lstrip().startswith(
                ("=", "+", "-", "@", "\t", "\r")
            ):
                safe[k] = "'" + v
        writer.writerow(safe)
    return out.getvalue()
