# WhereToLive: design proposal

**Status:** for both team members to review. **Last updated:** 2026-12-10

This document covers what the tables mean, which parts we must build, and how they satisfy the project PDF. The [spec](spec.md) holds the details: cleaning decisions and their evidence, the full SQL schema, and the ranking formula.

## 1. The tables

| Table | One row represents | Example | Rows |
|---|---|---|---|
| `Region` | A part of the world | Western Asia, in Asia | 17 |
| `Country` | A country or territory | `ISR`, Israel, Western Asia | 217 |
| `CountryAlias` | One spelling of a country name found in a source | "Ivory Coast" → `CIV`, matched manually | about 220 |
| `Source` | A dataset that supplied values | World Bank, its link and license | 3 |
| `Indicator` | Something we measure | Life expectancy, years, higher is better | 26 |
| `Measurement` | One value for one country, indicator and year | `AFG`, adult mortality, 2002: repaired, originally 3 | 130,725 |

How they connect:
- A region contains many countries. A country has many spellings.
- A source provides many indicators.
- `Measurement` connects countries and indicators, with the year as part of its key. It is the many-to-many relationship from the lectures, with attributes of its own.

The ER diagram is in [spec section 5.1](spec.md#51-er-diagram).

### 1.1 What each table is for

- **`Region`** supports the region filter and the regional averages in Compare and Trends.
- **`Country`** gives every source one shared identity, the ISO code. Without it we could not join them.
- **`CountryAlias`** is the result of entity resolution. It records how each spelling was matched, and the Data quality screen reads it.
- **`Source`** says where values come from, so the application can cite them.
- **`Indicator`** holds the unit, the direction (is higher better?) and the valid range. Ranking and validation both depend on it.
- **`Measurement`** holds the data, plus whether each value is original, repaired or imputed.

## 2. Can we have 5 tables instead of 6?

Yes, but we recommend 6. These are the options:

| Remove | What happens | Verdict |
|---|---|---|
| `Source` | If link and license move into `Indicator`, the World Bank's details repeat in 19 rows. Then `source → url, license` has a left side that is not a key, which breaks 3NF. It stays correct only if we keep just the source's name | **Best option if we must have 5** |
| `Region` | If continent moves into `Country`, `region → continent` breaks 3NF in the same way. It stays correct only if we drop the continent | Possible, but loses the continent |
| `CountryAlias` | A country has several spellings, and they do not fit in one column. We would have to keep them in a file, outside the database | No. It is the evidence of our main cleaning task |
| `Indicator` | Units and directions would repeat across thousands of measurements | No |
| `Country` or `Measurement` | Nothing left to build on | No |

**Why 6 is better here**
1. Each table exists because of a functional dependency, so every table is a point we can defend with the lecture material.
2. `Region` and `Source` are tiny and cost one simple join each.
3. The lecturer's sample project has 5 tables (Trail, Region, POI, TrailPoi, Review), so 6 is the same scale.

**If the lecturer asks for fewer:** drop `Source`, keep a `source` name column in `Indicator`, and move links and licenses to the report.

## 3. Tested before building

We ran the schema in a temporary PostgreSQL 18 with the trial data (130,725 values).

**Constraints.** The database rejected all six bad changes we tried: a duplicate key, an unknown country, a value out of range, an invalid year, a "repaired" value without its original, and deleting a region in use.

**Indexes.** Median of 7 runs:

| Query | Primary key only | With `Measurement(indicator_id, year)` |
|---|---|---|
| One indicator in one year | 1.79 ms, 1,106 pages read | **0.05 ms, 53 pages read** |
| Full ranking, 6 indicators | 13.7 ms, 1,162 pages read | **5.0 ms, 245 pages read** |
| Trend for one country | 0.03 ms | 0.03 ms, no change |

- We keep this index. It reads about 5 to 20 times fewer pages.
- We dropped the planned index on `Country(region_id)`. With 217 rows, PostgreSQL reads the whole table and ignores it.

These numbers are from one computer and will be measured again on the final database.

## 4. Components to build

```
etl/
  download.py          fetch raw datasets                       DONE
  cleaning/
    names.py           entity resolution: country names
    similarity.py      3-grams, Jaccard, Levenshtein (our own code)
    consistency.py     inclusion and functional dependencies
    errors.py          detect wrong values, repair by update or deletion
    impute.py          KNN imputation (our own code)
    aliases.csv        the 24 manual name matches
  clean.py             run the cleaning steps in order, write data/clean/ and a log
  validate.py          compare repairs with official WHO data
  load.py              create the tables and load the clean data
sql/
  schema.sql           tables, constraints, trigger
  indexes.sql          the index
  queries/             one file per query used by the application
backend/               FastAPI: one endpoint per screen
frontend/              React and TypeScript: five screens
tests/                 cleaning functions, constraints, ranking
docs/                  spec, design, report
data/raw/, data/clean/ generated, not in git
```

### 4.1 Cleaning files

Each lecture topic has its own file, so it is easy to show in the evaluation meeting.

| File | Input → output | Lecture topic |
|---|---|---|
| `similarity.py` | Two strings → similarity or distance | Q-grams, Jaccard, edit distance |
| `names.py` | Raw names → ISO codes and match method | Entity resolution |
| `consistency.py` | Values → values that satisfy the dependencies | Inclusion and functional dependencies, deletion repair |
| `errors.py` | Values → flagged values | Outliers, update repair |
| `impute.py` | Values with gaps → filled and marked values | Missing values, KNN |

Every file returns its counts, and `clean.py` writes them to one log. The report takes its numbers from that log.

### 4.2 Backend endpoints

| Endpoint | Screen |
|---|---|
| `GET /api/options` | Lists of indicators, countries, regions and presets for all screens |
| `POST /api/rank` | Rank |
| `GET /api/compare` | Compare |
| `GET /api/trends` | Trends |
| `GET /api/similar` | Similar countries |
| `GET /api/quality` | Data quality |

Each endpoint runs SQL from `sql/queries/` with parameters, which also prevents SQL injection. Calculations happen in SQL, not in Python.

### 4.3 Frontend screens

Rank, Compare, Trends, Similar countries and Data quality. [Spec section 7](spec.md#7-what-the-system-gives-the-user) says what each one shows. We keep the styling simple, because the PDF puts data management above the interface.

## 5. Requirements

| # | The PDF asks for | How we satisfy it | State |
|---|---|---|---|
| 1 | Data from public online sources | 6 datasets, fetched by `download.py` | Done |
| 2 | At least one non-trivial data challenge | Four: integration, entity resolution, inconsistent values, missing values | Planned and measured |
| 3 | Relational schema with primary keys, foreign keys, constraints | 6 tables in BCNF | Designed and tested |
| 3 | Rationale for major design decisions | Section 2 here, spec section 5 | Written |
| 4 | Implementation in a relational DBMS | PostgreSQL 18 | Not started |
| 4 | Enough data for realistic usage | About 130,000 values | Planned and measured |
| 4 | Indexes where beneficial | One index, kept because it was measured | Tested |
| 5 | Meaningful SQL | Ranking, regional averages, similarity, quality summary | Ranking query tested |
| 6 | A simple application | Five screens | Not started |
| D1 | Report of up to 5 pages with 5 required parts | [report.md](report.md) | Drafting in parallel |
| D2 | GitHub repository | This repository | Done |
| D3 | Evaluation meeting | Question list in spec section 9 | Prepare at the end |

## 6. Documentation alongside the code

A step is finished only when its report section is updated in the same commit.

| Step | We build | We update in the report |
|---|---|---|
| 1. Data and plan | `download.py`, spec, this proposal | Data sources, first draft of challenges and design |
| 2. Schema | `sql/schema.sql` | Database design, ER diagram image |
| 3. Cleaning | `etl/cleaning/`, `clean.py`, `validate.py`, tests | Challenges: numbers from the log |
| 4. Load and index | `load.py`, `indexes.sql` | Design: index measurements |
| 5. Queries and backend | `sql/queries/`, `backend/` | Representative SQL queries |
| 6. Frontend | `frontend/` | Application overview, screenshot |
| 7. Final pass | Fixes, demo rehearsal | Cut to 5 pages and export as PDF |

**Splitting the work.** Step 2 comes first because everything depends on it. After that one person can take cleaning (step 3) while the other writes the queries (step 5) against trial data. Both of us should be able to explain every part, since the evaluation meeting covers the whole project.

## 7. Still open

- [ ] Both members approve this proposal.
- [ ] Confirm the licenses of the WHO, World Bank and ISO data.
- [ ] Due date: the PDF says "TBA".
