# WhereToLive

> Final project for the **Data Management** course (Fall 26-27).

WhereToLive helps decide where to live. It brings nine public datasets about countries, their climate and the cost of living in their cities into one PostgreSQL database, and answers questions such as "which countries fit what matters to me?", "which safe countries have a mild January?" and "where is rent affordable on a local salary?". The focus is on **data cleaning and integration**, a **sound relational design** (keys, constraints, normal forms), **indexes** and **SQL**. The interface is kept simple.

**Status:** the data pipeline, the database, the SQL queries and the application are done and tested. The final report is next.

## Documents

- [docs/design.md](docs/design.md): **start here.** What each table means, the parts to build, and how we meet the requirements
- [docs/spec.md](docs/spec.md): the datasets, every cleaning decision with its evidence, the schema and the ranking
- [docs/cleaning_rules.md](docs/cleaning_rules.md): every cleaning rule, why we chose it and where the code is
- [docs/report.md](docs/report.md): the course report, updated after each step
- [sql/schema.sql](sql/schema.sql): the 5 tables, their constraints and indexes, and one view
- [sql/index_timing.py](sql/index_timing.py): measures each query with and without the indexes
- [sql/queries](sql/queries): the SQL behind every screen. Calculations use only SQL from the course.
- [docs/archive/project_ideas.md](docs/archive/project_ideas.md): the four ideas we compared before choosing this one

## The data

| What | Rows | From |
|---|---|---|
| Regions and countries | 17 and 217 | ISO 3166 country list |
| 16 yearly indicators, 1990–2024 | 7,576 country-years | World Bank, World Happiness Report, WHO (Kaggle) |
| Monthly temperature and rain | 91,140 | World Bank Climate Knowledge Portal |
| Seven prices per city, 2022 | 4,840 cities | Global Cost of Living (Kaggle, from Numbeo) |
| One place per city | 4,802 cities | GeoNames |

Two more sources help without being loaded: the 2015–2019 happiness reports (more spellings of country names) and the official WHO data (to check our repairs). Links and licenses are in [spec section 3](docs/spec.md#3-datasets).

In total: **5 tables, 103,790 rows and 294,856 values.**

## Build the database

You need Python 3.11 or newer and PostgreSQL 18 running.

1. Install the packages: `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and write your own PostgreSQL password in it. Git ignores `.env`, so the password stays on your computer.
3. Run `python etl/load.py`.

That is all: the clean data is in git (`data/clean/`), so `load.py` builds exactly the database that the report describes, without downloading anything. It creates the database `wheretolive` and should report 103,790 rows. Running it again rebuilds the 5 tables from the clean files.

**To redo the cleaning from the sources:**

```
python etl/download.py
python etl/clean.py
python etl/load.py
```

`download.py` fetches all datasets into `data/raw/` (about 71 MB, most of it the GeoNames list of places) and needs no Kaggle account. `clean.py` writes one CSV per table into `data/clean/`, plus a log of every change.

**Did we get the same data?** `clean.py` prints a `fingerprint`. Ours is **`0e1d03978e35`**, and `git status` shows whether any clean file changed. If something did, a source was probably updated: compare `data/raw/manifest.json` on both computers.

## Check it

- `python sql/demo.py` runs every query with example values; `python sql/demo.py --plan rank` also shows how PostgreSQL runs one.
- `python etl/validate.py` measures how accurate the cleaning is, against official WHO data and by hiding known values.
- `python -m pytest` runs 85 tests: the cleaning rules, the clean data, the constraints, the queries and the API. The last three need the loaded database.

## Run the application

The backend is FastAPI; the six screens are React and TypeScript. You also need [Node.js](https://nodejs.org/) 22.12 or newer (or 20.19 and later 20.x versions) to build the screens; check yours with `node --version`.

**For the demo**, build the screens once, then one command serves everything:

```
cd frontend
npm install
npm run build
cd ..
uvicorn backend.app:app
```

Open `http://localhost:8000`. `http://localhost:8000/docs` lists every endpoint of the API and lets you call it; each runs one or two files from `sql/queries/`.

**While changing the screens**, run the two parts side by side, so a saved change shows at once:

```
uvicorn backend.app:app --reload          in one terminal
cd frontend && npm run dev                in another; open http://localhost:5173
```

## Repository layout

```
etl/            download.py, clean.py, validate.py, load.py
etl/cleaning/   one file per cleaning topic, and the lists we checked by hand
sql/            schema.sql, queries/ (one file per question), demo.py
backend/        the FastAPI app: one endpoint per screen
frontend/       the React screens; src/screens/ has one file per screen
tests/          the tests above
docs/           design, spec, cleaning rules, report
data/raw/       the downloaded sources (not in git)
data/clean/     one CSV per table, and the logs of every change (in git)
```

## Tech stack

PostgreSQL 18 · Python (pandas) for cleaning · FastAPI backend with handwritten SQL · React and TypeScript frontend.

## Next steps

- [x] Pick an idea
- [x] Choose the datasets and measure their problems
- [x] Write and test the cleaning pipeline
- [x] Write the database tables
- [x] Write and test the script that loads the database
- [x] Review the design and the tables
- [x] Write and test the SQL queries
- [x] Use only SQL from the course for the calculations
- [x] Give every city one place, so that one place is one row
- [x] Build the backend: one endpoint per screen
- [x] Build the screens in React
- [ ] Final report and demo, following the [work order](docs/spec.md#10-work-order)
