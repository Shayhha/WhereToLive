# WhereToLive: design proposal

**Status:** for both team members to review. **Last updated:** 2026-12-10

This document covers what the tables and fields mean, which parts we must build, and how they satisfy the project PDF. The [spec](spec.md) holds the details: cleaning decisions and their evidence, the full SQL schema, and the ranking formula.

## 1. The tables

We follow the lecturer's sample project, HikeSmart: each table is a real thing with named columns.

| Table | One row is | Rows |
|---|---|---|
| `Region` | A part of the world | 17 |
| `Country` | A country or territory | 217 |
| `Happiness` | One country's happiness survey in one year | 2,359 |
| `Economy` | One country's economy in one year | 7,560 |
| `Health` | One country's health in one year | 7,560 |
| `Society` | One country's education, safety and services in one year | 7,535 |
| **Total** | 130,725 values | **25,248** |

| HikeSmart | WhereToLive |
|---|---|
| `Trail` is located in a `Region` | `Country` is located in a `Region` |
| `Review` is a weak entity of `Trail` | The four yearly tables are weak entities of `Country` |
| `CHECK (length > 0)` | `CHECK (gdp_per_person > 0)` |
| Index on trail length | Index on `year` |

HikeSmart also has a many-to-many relationship between trails and attractions. Our data has no natural one, so we do not invent it.

The ER diagram and full SQL are in [spec section 5](spec.md#5-database-design).

## 2. The fields

PK is the primary key and FK is a foreign key. "Filled" is the share of the table's rows with a value after cleaning. WB is the World Bank.

**`Region`**

| Field | Meaning |
|---|---|
| `region_id` (PK) | Number we assign |
| `name` | Region, such as Western Asia |
| `continent` | Continent, such as Asia |

**`Country`**

| Field | Meaning |
|---|---|
| `iso3` (PK) | International 3-letter code, such as ISR |
| `name` | Country name |
| `region_id` (FK) | The region it belongs to |

The four tables below also have `iso3` (FK) and `year`. Together they are the primary key, so a country has one row per year.

**`Happiness`** (2005–2023, 164 countries)

| Field | Meaning | Source column | Filled |
|---|---|---|---|
| `score` | Life rating, 0 to 10 | `Life Ladder` | 100% |
| `social_support` | Share who have someone to count on | `Social support` | 100% |
| `freedom` | Share satisfied with their freedom to choose | `Freedom to make life choices` | 100% |
| `generosity` | Donations, adjusted for income; can be negative | `Generosity` | 100% |
| `corruption` | Share who see corruption as widespread | `Perceptions of corruption` | 97% |

**`Economy`** (1990–2024, 216 countries)

| Field | Meaning | Source column | Filled |
|---|---|---|---|
| `population` | Number of people | WB `SP.POP.TOTL` | 100% |
| `gdp_per_person` | Income per person, adjusted for prices | WB `NY.GDP.PCAP.PP.KD` | 90% |
| `unemployment` | % of the workforce | WB `SL.UEM.TOTL.ZS` | 84% |
| `inflation` | Yearly price change, % | WB `FP.CPI.TOTL.ZG` | 80% |
| `gini` | Income inequality, 0 is equal | WB `SI.POV.GINI` | **30%** |

**`Health`** (1990–2024, 216 countries)

| Field | Meaning | Source column | Filled |
|---|---|---|---|
| `life_expectancy` | Years at birth | WB `SP.DYN.LE00.IN` | 100% |
| `infant_mortality` | Deaths per 1,000 births | WB `SP.DYN.IMRT.IN` | 91% |
| `adult_mortality` | Deaths between 15 and 60, per 1,000 people | WHO `Adult Mortality` | **38%**, 2000–2015 |
| `health_spending` | % of GDP | WB `SH.XPD.CHEX.GD.ZS` | 63% |
| `physicians` | Per 1,000 people | WB `SH.MED.PHYS.ZS` | 82% |
| `clean_water` | % with basic drinking water | WB `SH.H2O.BASW.ZS` | 70% |
| `sanitation` | % with basic sanitation | WB `SH.STA.BASS.ZS` | 69% |
| `air_pollution` | Fine particles (PM2.5) in the air | WB `EN.ATM.PM25.MC.M3` | 90% |

**`Society`** (1990–2024, 216 countries)

| Field | Meaning | Source column | Filled |
|---|---|---|---|
| `schooling_years` | Years of school a child can expect | WHO `Schooling` | **37%**, 2000–2015 |
| `education_spending` | % of GDP | WB `SE.XPD.TOTL.GD.ZS` | 76% |
| `secondary_enrolment` | Pupils as % of the age group; can pass 100 | WB `SE.SEC.ENRR` | 79% |
| `tertiary_enrolment` | Students as % of the age group; can pass 100 | WB `SE.TER.ENRR` | 71% |
| `homicide_rate` | Per 100,000 people | WB `VC.IHR.PSRC.P5` | 69% |
| `women_in_parliament` | % of seats | WB `SG.GEN.PARL.ZS` | 70% |
| `internet_users` | % of people | WB `IT.NET.USER.ZS` | 94% |
| `electricity_access` | % of people | WB `EG.ELC.ACCS.ZS` | 93% |

Adult mortality and schooling stay although they end in 2015, because they hold the clearest errors we repair. Gini stays as an optional indicator. `physicians` has the largest share of estimated values: 2,351 of 6,227.

### 2.1 What cleaning keeps

| Source | Rows before | Rows kept |
|---|---|---|
| Happiness history | 2,363 | 2,359. Somaliland has no ISO code |
| WHO | 2,938 | 2,933. Five rows had no usable value |
| World Bank, country-years | 7,560 | 7,560. Only groups such as "Arab World" are removed |

Of the 120,590 values we started with, 61 are lost and 463 are repaired. Filling short gaps adds 10,196.

## 3. Why six tables

- **Fewer?** Happiness, Economy, Health and Society share the key `(iso3, year)`, so they could be one table with 26 columns. It would be correct but hard to read, and most rows would have empty happiness columns. `Region` cannot move into `Country`, because `region → continent` would break 3NF.
- **More?** We considered a `CleaningLog` table. We keep those records in files, so that every table describes countries and not our process.
- **What we replaced.** Our first design had one generic `Measurement` table with one value per row. It had about 131,000 rows for the same data, but no table showed a country's data directly.

### 3.1 Tested before building

We ran the schema from the spec in a temporary PostgreSQL 18 with all the trial data. Every row loaded, and the database rejected all seven bad changes we tried: a duplicate country-year, an unknown country, a negative GDP, a schooling value of 0, the year 1800, a happiness row without a score, and deleting a region in use.

The `year` indexes cut the ranking query from 2.5 to 1.3 ms, and a filter on GDP from 0.74 to 0.11 ms. Details are in [spec section 6](spec.md#6-indexes).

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
  schema.sql           tables and constraints
  indexes.sql          the year indexes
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

`clean.py` runs them in order and writes to `data/clean/`:
- one CSV per table, ready to load;
- `name_matches.csv`: every name, its country and how it was matched;
- `changes.csv`: every repaired or filled value, with the original;
- `summary.json`: the counts used in the report.

### 4.2 Backend endpoints

| Endpoint | Screen |
|---|---|
| `GET /api/options` | Lists of indicators, countries, regions and presets for all screens |
| `POST /api/rank` | Rank |
| `GET /api/compare` | Compare |
| `GET /api/trends` | Trends |
| `GET /api/similar` | Similar countries |
| `GET /api/search` | Search |

Each endpoint runs SQL from `sql/queries/` with parameters, which also prevents SQL injection. Calculations happen in SQL, not in Python.

### 4.3 Frontend screens

Rank, Search, Compare, Trends and Similar countries. [Spec section 7](spec.md#7-what-the-system-gives-the-user) says what each one shows. We keep the styling simple, because the PDF puts data management above the interface.

## 5. Requirements

| # | The PDF asks for | How we satisfy it | State |
|---|---|---|---|
| 1 | Data from public online sources | 6 datasets, fetched by `download.py` | Done |
| 2 | At least one non-trivial data challenge | Four: integration, entity resolution, inconsistent values, missing values | Planned and measured |
| 3 | Relational schema with primary keys, foreign keys, constraints | 6 tables in BCNF | Designed and tested |
| 3 | Rationale for major design decisions | Section 3 here, spec section 5 | Written |
| 4 | Implementation in a relational DBMS | PostgreSQL 18 | Not started |
| 4 | Enough data for realistic usage | About 25,000 rows with 130,000 values | Planned and measured |
| 4 | Indexes where beneficial | An index on `year` in each yearly table, kept because it was measured | Tested |
| 5 | Meaningful SQL | Ranking, search, regional averages, similarity | Ranking query tested |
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
