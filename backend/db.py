"""The connection to PostgreSQL, and a way to run one query file from sql/queries/.

All SQL lives in sql/queries/, one file per question, so the API only passes parameters.
"""

import os
from functools import cache
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parent.parent
QUERIES = ROOT / "sql" / "queries"

load_dotenv(ROOT / ".env")  # PGHOST, PGUSER, PGPASSWORD... are read by psycopg itself
os.environ.setdefault("PGDATABASE", "wheretolive")


@cache
def query(name):
    """The text of sql/queries/<name>.sql, read once."""
    return (QUERIES / f"{name}.sql").read_text("utf-8")


def run(name, parameters=None):
    """Run one query file. Returns its rows as a list of dicts, ready to send as JSON."""
    with psycopg.connect(row_factory=dict_row) as connection:
        return connection.execute(query(name), parameters or {}).fetchall()
