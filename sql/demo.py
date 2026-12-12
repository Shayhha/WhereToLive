"""Run every query in sql/queries/ with example values and show the first rows.

    python sql/demo.py              all queries
    python sql/demo.py rank cities  only these
    python sql/demo.py --plan rank  also show how PostgreSQL runs it (EXPLAIN ANALYZE)
"""

import argparse
import os
import sys
from pathlib import Path

import pandas as pd
import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
QUERIES = ROOT / "sql" / "queries"

BALANCED = (
    '{"happiness": 3, "freedom": 3, "gdp_per_person": 3,'
    ' "life_expectancy": 3, "homicide_rate": 3, "unemployment": 3}'
)
NO_FILTERS = dict.fromkeys(
    "region_id min_happiness min_gdp min_life_expectancy max_unemployment max_homicide_rate"
    " month min_temp max_temp max_rain".split()
)
EXAMPLES = {
    "rank": {"weights": BALANCED, "year": 2023, "region_id": None},
    "not_ranked": {"weights": BALANCED, "year": 2023, "region_id": None},
    # Safe, with a mild and dry January
    "search": {
        **NO_FILTERS,
        "year": 2022,
        "max_homicide_rate": 2,
        "month": 1,
        "min_temp": 10,
        "max_temp": 20,
        "max_rain": 60,
    },
    "cities": {"max_rent": 800, "iso3": None, "only_enough_data": True, "name": None},
    "compare": {"countries": ["ISR", "PRT"], "year": 2022},
    "compare_climate": {"countries": ["ISR", "PRT"], "year": 2022},
    "trends": {"iso3": "ISR", "indicator": "life_expectancy"},
    "region_leader": {"iso3": "ISR", "indicator": "life_expectancy"},
    "similar": {"iso3": "ISR", "year": 2022},
    "countries": {},
    "indicators": {},
}


def connect():
    load_dotenv(ROOT / ".env")
    os.environ.setdefault("PGDATABASE", "wheretolive")
    return psycopg.connect()


def run(connection, name, parameters):
    cursor = connection.execute((QUERIES / f"{name}.sql").read_text("utf-8"), parameters)
    return pd.DataFrame(cursor.fetchall(), columns=[column.name for column in cursor.description])


def main():
    parser = argparse.ArgumentParser(description="Run the queries with example values.")
    parser.add_argument("names", nargs="*", metavar="query", help=", ".join(EXAMPLES))
    parser.add_argument("--plan", action="store_true", help="show EXPLAIN ANALYZE")
    args = parser.parse_args()
    if unknown := set(args.names) - set(EXAMPLES):
        parser.error(f"unknown query: {', '.join(sorted(unknown))}")

    sys.stdout.reconfigure(encoding="utf-8")  # city names have letters that Windows may not print
    with connect() as connection:
        for name in args.names or EXAMPLES:
            result = run(connection, name, EXAMPLES[name])
            print(f"\n== {name}: {len(result)} rows, {EXAMPLES[name]}")
            print(result.head(10).to_string(index=False, max_colwidth=40))
            if args.plan:
                text = "EXPLAIN ANALYZE " + (QUERIES / f"{name}.sql").read_text("utf-8")
                print(*(row[0] for row in connection.execute(text, EXAMPLES[name])), sep="\n")


if __name__ == "__main__":
    main()
