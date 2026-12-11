"""Create the tables in PostgreSQL and fill them with the clean data.

    python etl/load.py         needs data/clean/, see clean.py

The connection comes from the .env file, see .env.example. The database is created if it does
not exist. Running it again rebuilds our 5 tables and touches nothing else. Everything happens
in one transaction, so if a row breaks a constraint the database stays as it was.
"""

import csv
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql

ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT / "data" / "clean"
SCHEMA = ROOT / "sql" / "schema.sql"

# Parents first, because a foreign key needs the row it points to.
TABLES = {
    "region": "region.csv",
    "country": "country.csv",
    "countryyear": "country_year.csv",
    "climate": "climate.csv",
    "city": "city.csv",
}
# These ids come from the files, so their counters must continue after the last one.
SERIAL_IDS = {"region": "region_id", "city": "city_id"}


def create_database(name):
    with psycopg.connect(dbname="postgres", autocommit=True) as connection:
        if connection.execute("SELECT 1 FROM pg_database WHERE datname = %s", [name]).fetchone():
            return
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        print(f"Created the database {name}")


def copy_file(connection, table, path):
    """Load a CSV with COPY, the fast way to insert many rows. An empty cell becomes NULL."""
    with open(path, encoding="utf-8", newline="") as file:
        columns = next(csv.reader([file.readline()]))
        command = sql.SQL("COPY {} ({}) FROM STDIN WITH (FORMAT csv)").format(
            sql.Identifier(table), sql.SQL(", ").join(map(sql.Identifier, columns))
        )
        with connection.cursor().copy(command) as copy:
            while block := file.read(1 << 20):
                copy.write(block)


def load(connection):
    """Rebuild the tables. Returns {table: number of rows}."""
    connection.execute("DROP VIEW IF EXISTS YearlyValue")  # it depends on the tables
    for table in reversed(TABLES):
        connection.execute(sql.SQL("DROP TABLE IF EXISTS {}").format(sql.Identifier(table)))
    connection.execute(SCHEMA.read_text("utf-8"))
    for table, file_name in TABLES.items():
        copy_file(connection, table, CLEAN_DIR / file_name)
    for table, column in SERIAL_IDS.items():
        connection.execute(
            sql.SQL("SELECT setval(pg_get_serial_sequence({}, {}), max({})) FROM {}").format(
                table, column, sql.Identifier(column), sql.Identifier(table)
            )
        )
    count = sql.SQL("SELECT count(*) FROM {}")
    return {t: connection.execute(count.format(sql.Identifier(t))).fetchone()[0] for t in TABLES}


def main():
    missing = [name for name in TABLES.values() if not (CLEAN_DIR / name).exists()]
    if missing:
        sys.exit(f"Missing in data/clean/: {', '.join(missing)}. Run python etl/clean.py first.")

    load_dotenv(ROOT / ".env")  # PGHOST, PGUSER, PGPASSWORD... are read by psycopg itself
    database = os.environ.setdefault("PGDATABASE", "wheretolive")
    try:
        create_database(database)
        with psycopg.connect() as connection:
            rows = load(connection)
        with psycopg.connect(autocommit=True) as connection:
            connection.execute("ANALYZE")  # fresh statistics, so that the planner uses the indexes
    except psycopg.OperationalError as error:
        sys.exit(f"Could not connect to PostgreSQL. Check your .env file.\n{error}")

    for table, number in rows.items():
        print(f"  {table:<12} {number:>7,} rows")
    print(f"\nLoaded {sum(rows.values()):,} rows into the database {database}")


if __name__ == "__main__":
    main()
