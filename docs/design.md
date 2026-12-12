# WhereToLive: design proposal

**Status:** for both team members to review. **Last updated:** 2026-12-10

This document covers what the tables and fields mean, which parts we must build, and how they satisfy the project PDF. The [spec](spec.md) holds the details: cleaning decisions and their evidence, the full SQL schema, and the ranking formula.

## 1. The tables

We follow the lecturer's sample project, HikeSmart: five tables, and each one is a real thing with named columns.

| Table | One row is | Rows |
|---|---|---|
| `Region` | A part of the world | 17 |
| `Country` | A country or territory | 217 |
| `CountryYear` | One country in one year: happiness, economy, health, society | 7,576 |
| `Climate` | One country in one month: temperature and rain | 91,140 |
| `City` | One city: rent, salary and prices | 4,840 |
| **Total** | 294,856 values | **103,790** |

```mermaid
erDiagram
    Region ||--o{ Country : contains
    Country ||--o{ CountryYear : "has, per year"
    Country ||--o{ Climate : "has, per month"
    Country ||--o{ City : contains
    City |o--o{ City : "has boroughs"
```

| HikeSmart | WhereToLive |
|---|---|
| `Trail` is located in a `Region` | `Country` is located in a `Region` |
| `Review` is a weak entity of `Trail` | `CountryYear` and `Climate` are weak entities of `Country` |
| `POI`, a separate place | `City`, a separate place |
| `CHECK (length > 0)` | `CHECK (rent_center > 0)` |
| Index on trail length | Indexes on year, month and rent |

HikeSmart also has a many-to-many relationship between trails and attractions. Our data does not need one, so we do not invent it.

## 2. The fields

**PK** is the primary key and **FK** is a foreign key. "Filled" is the share of rows with a value after cleaning. WB is the World Bank. The full SQL is in [spec section 5](spec.md#5-database-design).

### 2.1 `Region`

| Field | Key | Meaning |
|---|---|---|
| `region_id` | **PK** | Number we assign |
| `name` | unique | Region, such as Western Asia |
| `continent` | | Continent, such as Asia |

### 2.2 `Country`

| Field | Key | Meaning |
|---|---|---|
| `iso3` | **PK** | International 3-letter code, such as ISR |
| `name` | unique | Country name |
| `region_id` | **FK** → `Region` | The region it belongs to |

### 2.3 `CountryYear` (1990–2024)

The primary key is `(iso3, year)`: a country has one row per year.

| Field | Key | Meaning | Source column | Filled |
|---|---|---|---|---|
| `iso3` | **PK, FK** → `Country` | Country | | 100% |
| `year` | **PK** | Year | | 100% |
| `happiness` | | Life rating, 0 to 10 | Happiness `Life Ladder` | 31% |
| `social_support` | | Share who have someone to count on | Happiness `Social support` | 31% |
| `freedom` | | Share satisfied with their freedom to choose | Happiness `Freedom to make life choices` | 31% |
| `corruption` | | Share who see corruption as widespread | Happiness `Perceptions of corruption` | 30% |
| `population` | | Number of people | WB `SP.POP.TOTL` | 100% |
| `gdp_per_person` | | Income per person, adjusted for prices | WB `NY.GDP.PCAP.PP.KD` | 90% |
| `unemployment` | | % of the workforce | WB `SL.UEM.TOTL.ZS` | 83% |
| `inflation` | | Yearly price change, % | WB `FP.CPI.TOTL.ZG` | 80% |
| `life_expectancy` | | Years at birth | WB `SP.DYN.LE00.IN` | 100% |
| `infant_mortality` | | Deaths per 1,000 births | WB `SP.DYN.IMRT.IN` | 91% |
| `adult_mortality` | | Deaths between 15 and 60, per 1,000 people | WHO `Adult Mortality` | 38% |
| `physicians` | | Doctors per 1,000 people | WB `SH.MED.PHYS.ZS` | 82% |
| `air_pollution` | | Fine particles (PM2.5) in the air | WB `EN.ATM.PM25.MC.M3` | 90% |
| `secondary_enrolment` | | Pupils as % of the age group; can pass 100 | WB `SE.SEC.ENRR` | 78% |
| `homicide_rate` | | Per 100,000 people | WB `VC.IHR.PSRC.P5` | 68% |
| `internet_users` | | % of people | WB `IT.NET.USER.ZS` | 94% |

The happiness fields look low because the survey covers 164 countries and starts in 2005. In 2023 it has 138 countries. Adult mortality covers only 2000–2015. We keep it because it holds the clearest errors we repair. `physicians` has the largest share of estimated values: 2,351 of 6,227.

### 2.4 `Climate` (1990–2024)

The primary key is `(iso3, year, month)`: a country has one row per month.

| Field | Key | Meaning | Source | Filled |
|---|---|---|---|---|
| `iso3` | **PK, FK** → `Country` | Country | | 100% |
| `year` | **PK** | Year | | 100% |
| `month` | **PK** | Month, 1 to 12 | | 100% |
| `temperature` | | Average temperature, °C | Climate API `tas` | 100% |
| `rainfall` | | Total rain, mm | Climate API `pr` | 100% |

### 2.5 `City` (prices from 2022, in US dollars)

| Field | Key | Meaning | Source column | Filled |
|---|---|---|---|---|
| `city_id` | **PK** | Number we assign | | 100% |
| `name` | unique with `iso3` | City name | `city` | 100% |
| `iso3` | **FK** → `Country` | Country | `country` | 100% |
| `geonames_id` | unique | The place in GeoNames, so one place is one row | GeoNames | 99% |
| `latitude`, `longitude` | | Where the place is | GeoNames | 99% |
| `part_of` | **FK** → `City` | The city that this one is a borough of (13 cities) | checked by hand | 0.3% |
| `rent_center` | | Monthly rent, 1 bedroom, city centre | `x48` | 77% |
| `rent_outside` | | Monthly rent, 1 bedroom, outside the centre | `x49` | 77% |
| `salary` | | Average monthly salary after tax | `x54` | 73% |
| `meal` | | Cheap restaurant meal | `x1` | 93% |
| `transport_ticket` | | One-way ticket; can be free | `x28` | 71% |
| `utilities` | | Monthly electricity, heating, water and waste, 85 m² | `x36` | 92% |
| `internet` | | Monthly internet, 60 Mbps or more | `x38` | 95% |
| `enough_data` | | Whether the source had enough contributors (922 cities) | `data_quality` | 100% |

### 2.6 What cleaning keeps

| Source | Rows before | Rows kept |
|---|---|---|
| Happiness history | 2,363 | 2,359. Somaliland has no ISO code |
| WHO, rows with adult mortality | 2,928 | 2,897. 31 wrong values could not be repaired |
| World Bank, country-years | 7,560 | 7,560. Only groups such as "Arab World" are removed |
| Climate, our countries, 1990–2024 | 91,140 | 91,140 |
| City prices | 4,956 | 4,840. 11 are outside our countries, 1 is the same town as another, and 104 have none of our prices |

Of the 294,856 values, 288,061 are original, 450 are repaired and 6,345 are estimated.

## 3. Why these five tables

- **Why one `CountryYear` table?** An earlier version split it into Happiness, Economy, Health and Society. All four had the same key, so most queries had to join them back together.
- **Why 16 yearly fields and not 26?** We removed the weakest and least useful, such as Gini, which had data for only 60 countries in 2023.
- **Fewer tables?** `Climate` has a row per month and `City` a row per city, so neither fits into `CountryYear`. `Region` cannot move into `Country`, because `region → continent` would break 3NF.
- **More tables?** We looked at visa rules and migration. They add rows, but they do not answer "where should I live?" as directly.
- **Is most of the data just climate?** 88% of the rows are. They give the database a realistic size and make the indexes worthwhile. The cleaning challenges are in `CountryYear` and `City`.

### 3.1 Tested before building

We ran the schema from the spec in a temporary PostgreSQL 18 with all the trial data. All 103,791 rows loaded, and the database rejected all eight bad changes we tried: a duplicate country-year, an unknown country, a negative GDP, month 13, a duplicate city, a rent of 0, a survey answer without a happiness score, and deleting a region in use. `tests/test_constraints.py` now tries these changes, a year that cannot be real, and the update and delete rules against the loaded database, and undoes each one.

On the final database, indexes cut the climate search from 2.7 to 1.3 ms, similar countries from 2.1 to 1.2 ms, and a search for low rents from 1.1 to 0.75 ms (`python sql/index_timing.py`). Details are in [spec section 6](spec.md#6-indexes).

## 4. Components to build

```
etl/
  download.py          fetch raw datasets                       DONE
  cleaning/
    sources.py         read every raw file into the same shape   DONE
    names.py           entity resolution: country names   DONE
    places.py          entity resolution: one GeoNames place per city   DONE
    city_places.csv    the 31 city matches checked by hand   DONE
    city_parts.csv     the 13 boroughs checked by hand   DONE
    similarity.py      3-grams, Jaccard, Levenshtein (our own code)   DONE
    consistency.py     inclusion and functional dependencies   DONE
    errors.py          detect wrong values, repair by update or deletion   DONE
    impute.py          KNN imputation (our own code)   DONE
    aliases.csv        the 31 manual name matches   DONE
  clean.py             run the cleaning steps in order, write data/clean/ and a log   DONE
  validate.py          compare repairs with official WHO data   DONE
  load.py              create the tables and load the clean data   DONE
sql/
  schema.sql           tables, constraints, the three indexes and one view   DONE
  queries/             one file per query used by the application   DONE
  demo.py              run the queries with example values   DONE
backend/               FastAPI: one endpoint per screen   DONE
frontend/              React and TypeScript: six screens   DONE
tests/                 cleaning, clean data, constraints, queries and the API   DONE
docs/                  spec, design, report
data/raw/              downloaded, not in git
data/clean/            written by clean.py, in git, so load.py works without downloading
```

### 4.1 Cleaning files

Each lecture topic has its own file, so it is easy to show in the evaluation meeting. [Spec section 4.0](spec.md#40-cleaning-plan) lists what each dataset needs, the order of the steps and the expected result of each.

| File | Input → output | Lecture topic |
|---|---|---|
| `sources.py` | Raw files → rows with the same shape | Data integration |
| `similarity.py` | Two strings → similarity or distance | Q-grams, Jaccard, edit distance |
| `names.py` | Raw names → ISO codes and match method | Entity resolution |
| `places.py` | Cities → GeoNames places; the same place twice is merged | Entity resolution, deletion repair |
| `consistency.py` | Values → values that satisfy the dependencies | Inclusion and functional dependencies, deletion repair |
| `errors.py` | Values → flagged values | Outliers, update repair |
| `impute.py` | Values with gaps → filled and marked values | Missing values, KNN |

`clean.py` runs them in order and writes to `data/clean/`:
- one CSV per table, ready to load;
- `name_matches.csv`: every name, its country and how it was matched;
- `changes.csv`: every repaired or filled value, with the original;
- `summary.json`: the counts used in the report;
- `validation.json`: how accurate the repairs and estimates are, from `validate.py`.

### 4.2 Backend endpoints

| Endpoint | Screen | Runs |
|---|---|---|
| `GET /api/options` | All: the choices on every screen | `indicators.sql`, `countries.sql`, plus labels and presets from `backend/catalog.py` |
| `POST /api/rank` | Rank | `rank.sql`, `not_ranked.sql` |
| `GET /api/search` | Search | `search.sql` |
| `GET /api/cities` | Cities | `cities.sql` |
| `GET /api/compare` | Compare | `compare.sql`, `compare_climate.sql` |
| `GET /api/trends` | Trends | `trends.sql`, `region_leader.sql` |
| `GET /api/similar` | Similar countries | `similar.sql` |

Each endpoint runs SQL from `sql/queries/` with parameters, which also prevents SQL injection. Calculations happen in SQL, not in Python; the API only checks the parameters, for example that an importance is 0 to 5 and that Compare gets 2 to 4 countries. The labels, units and presets of the indicators are text for the screens, so they live in `backend/catalog.py` rather than in a table; a test checks that it agrees with the view about which way is better.

Run it with `uvicorn backend.app:app --reload`. `http://localhost:8000/docs` lists every endpoint and lets you call it. Once the frontend is built, the same address serves the screens too.

### 4.3 Frontend screens

Rank, Search, Cities, Compare, Trends and Similar countries. [Spec section 7](spec.md#7-what-the-system-gives-the-user) says what each one shows. We keep the styling simple, because the PDF puts data management above the interface.

The screens are React and TypeScript, built with Vite, in `frontend/src/screens/`, one file per screen. They only show what the API returns; nothing is computed in the browser. Two screens have charts: Trends (a country, its region's average and the region's best, year by year) and Compare (monthly temperature and rain, as two charts, never two scales on one). Every chart has the same numbers as a table under it, and its colours were checked for colour blindness. In the demo, FastAPI serves the built screens, so one command runs everything.

## 5. Requirements

| # | The PDF asks for | How we satisfy it | State |
|---|---|---|---|
| 1 | Data from public online sources | 9 datasets, fetched by `download.py` | Done |
| 2 | At least one non-trivial data challenge | Four: integration, entity resolution, inconsistent values, missing values | Cleaning done |
| 3 | Relational schema with primary keys, foreign keys, constraints | 5 tables in BCNF | Designed and tested |
| 3 | Rationale for major design decisions | Section 3 here, spec section 5 | Written |
| 4 | Implementation in a relational DBMS | PostgreSQL 18 | Done |
| 4 | Enough data for realistic usage | About 104,000 rows with 295,000 values | Loaded |
| 4 | Indexes where beneficial | Three indexes, each kept because it was measured | Done |
| 5 | Meaningful SQL | Ranking, climate search, affordable cities, regional averages, similarity | Done |
| 6 | A simple application | Six screens | Not started |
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
| 4. Load and index | `load.py` | Design: index measurements |
| 5. Queries and backend | `sql/queries/`, `backend/` | Representative SQL queries |
| 6. Frontend | `frontend/` | Application overview, screenshot |
| 7. Final pass | Fixes, demo rehearsal | Cut to 5 pages and export as PDF |

**Splitting the work.** Step 2 comes first because everything depends on it. After that one person can take cleaning (step 3) while the other writes the queries (step 5) against trial data. Both of us should be able to explain every part, since the evaluation meeting covers the whole project.

## 7. Still open

- [x] Both members approve the tables.
- [ ] Two licenses are unclear: the Kaggle WHO file, and the city prices, which were scraped from Numbeo. See [spec section 3](spec.md#3-datasets).
- [ ] Due date: the PDF says "TBA".
