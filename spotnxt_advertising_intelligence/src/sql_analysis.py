"""
Execute analytical SQL queries against an in-memory SQLite database populated from
processed campaign_performance and competitor_ads tables.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd


def parse_named_queries(sql_text: str) -> dict[str, str]:
    """Parse '-- QUERY N: <name>' sections from the SQL file."""
    pattern = re.compile(r"--\s*QUERY\s+\d+:\s*([a-zA-Z0-9_]+)\s*\n(.*?)(?=(?:--\s*QUERY\s+\d+:|\Z))", re.S)
    queries: dict[str, str] = {}
    for match in pattern.finditer(sql_text):
        name = match.group(1).strip()
        body = match.group(2).strip().rstrip(";")
        queries[name] = body
    return queries


def run_sql_analytics(
    camp_df: pd.DataFrame,
    comp_df: pd.DataFrame,
    sql_file: Path,
    outputs_dir: Path,
) -> dict[str, pd.DataFrame]:
    """Run all SQL queries in SQLite and export CSVs to outputs/tables/sql_*.csv."""
    sql_text = sql_file.read_text(encoding="utf-8")
    queries = parse_named_queries(sql_text)

    tables_dir = outputs_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(":memory:")
    try:
        camp_df.to_sql("campaign_performance", conn, index=False, if_exists="replace")
        comp_df.to_sql("competitor_ads", conn, index=False, if_exists="replace")

        results: dict[str, pd.DataFrame] = {}
        for name, query in queries.items():
            res = pd.read_sql_query(query, conn)
            res.to_csv(tables_dir / f"sql_{name}.csv", index=False)
            results[name] = res
    finally:
        conn.close()

    return results
