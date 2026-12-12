# WhereToLive: choosing a place to live from nine public datasets

Shay Hahiashvili and Gal Israeli · Data Management, Ben-Gurion University · Code: [github.com/Shayhha/WhereToLive](https://github.com/Shayhha/WhereToLive)

## 1. Application overview

WhereToLive helps a person decide which country or city to move to. The user says what matters to them, such as income, health, safety or happiness, and the application ranks 217 countries and territories on public data from 1990 to 2024. It also finds countries that pass the user's limits, including the weather in a chosen month, finds cities where rent leaves most of the salary, compares 2 to 4 countries, shows how a country changed over time, and finds the countries most like a chosen one.

**How the ranking works.** On every indicator the user chooses, the best country gets 100 points, the worst gets 0, and every other country gets the share of the other countries it is better than. The user gives each indicator an importance from 1 to 5, and a country's score is the weighted average of its points. For example, in 2023 Israel is 9th of 136 countries on life expectancy (94 points) but 72nd of 135 on freedom (46 points). Its total of 71.5 places it 28th. A country may lack one chosen indicator and is then scored on the rest. Countries that lack more are listed separately, together with what they lack.

**Architecture.** PostgreSQL holds the data. A Python server built with FastAPI answers each screen by running one SQL file that we wrote by hand, with no ORM, and serves an interface written in React and TypeScript.

![Figure 1. The Rank screen: the user's priorities on top, and one card per country with its score, and its value and place on every indicator.](images/rank_screen.jpg)

## 2. Data sources

| # | Dataset | Role | Size |
|---|---|---|---|
| 1 | [World Happiness Report history](https://www.kaggle.com/datasets/jainaru/world-happiness-report-2024-yearly-updated) (Kaggle) | Happiness and three survey answers | 2,363 rows, 2005–2023 |
| 2 | [WHO Life Expectancy](https://www.kaggle.com/datasets/kumarajarshi/life-expectancy-who) (Kaggle) | Adult mortality | 2,938 rows, 2000–2015 |
| 3 | [World Bank indicators](https://data.worldbank.org/) (API) | 11 indicators: economy, health, education, safety, internet | 11 files, 1960–2025 |
| 4 | [Climate Knowledge Portal](https://climateknowledgeportal.worldbank.org/) (World Bank API, CRU TS 4.10) | Monthly temperature and rain | 246 codes, 1901–2025 |
| 5 | [Global Cost of Living](https://www.kaggle.com/datasets/mvieira101/global-cost-of-living) (Kaggle, from Numbeo) | Seven prices per city, 2022 | 4,956 cities |
| 6 | [ISO 3166 country list](https://github.com/lukes/ISO-3166-Countries-with-Regional-Codes) (GitHub) | Country codes, names and regions | 249 countries |
| 7 | [GeoNames](https://www.geonames.org/) | An id, other names and coordinates for every city | 237,779 places |
| 8 | [World Happiness Report 2015–2019](https://www.kaggle.com/datasets/unsdsn/world-happiness) (Kaggle) | Other spellings of country names | 5 files |
| 9 | [WHO Global Health Observatory](https://www.who.int/data/gho) (official API) | Answer key to check our repairs; never loaded | 4,440 rows per indicator |

Datasets 1–5 supply the values, 6–8 tell us which country or city a row is about, and 9 only checks our work. The yearly happiness reports (8) publish three-year averages, not yearly scores. We confirmed this by recomputing them, so we took only their names.

## 3. Data management challenges: combining and cleaning

### 3.1 How the nine datasets become one database

The sources never name things the same way, so every kind of thing gets **one identifier**, and every source is translated to it before anything is combined:

| Thing | Identifier | Translated from |
|---|---|---|
| Country | ISO code, such as `ISR` (from dataset 6) | Names in datasets 1, 2 and 5; codes in 3 and 4, which also contain non-countries |
| Country in a year | ISO code + year | Datasets 1, 2 and 3, each turned into rows of (country, year, field, value) |
| Country in a month | ISO code + year + month | Dataset 4 |
| City | GeoNames id (from dataset 7) | City name + country name in dataset 5 |

Once translated, combining is a join on the identifier: the yearly sources fill one row per country and year in `CountryYear`. When two sources give a value for the same field, we had to choose one (section 3.4).

### 3.2 The six cleaning problems

The data had six problems, each solved with a method from the course. A single script, `etl/clean.py`, solves them in the same order every time. Names come first, because every other step needs the identifier. Wrong values come before gaps, so a wrong value never helps to fill another.

| Problem | Method from the course | How much |
|---|---|---|
| 1. Countries spelled in 260 ways | Entity resolution: normalising, 3-gram Jaccard similarity | 260 spellings matched to ISO codes |
| 2. Cities with no shared key | Entity resolution with a reference list (GeoNames) | 4,905 of 4,945 cities placed, 1 duplicate merged, 4 moved to their real country |
| 3. Rows that are not countries | Inclusion dependency, deletion repair | 49 groups and 29 places deleted |
| 4. Two sources disagree | Functional dependency | 420 conflicts on life expectancy settled |
| 5. Wrong values | Outlier detection, update repair | 486 wrong values: 450 repaired, 36 left empty |
| 6. Missing values | KNN imputation | 6,345 values filled, 104 cities with no prices deleted |

Every decision behind these six is written down with its reason in [cleaning_rules.md](cleaning_rules.md), 43 in all. They include how each file is read, the stages of each method, what we chose not to change, and checks that stop the run when something unexpected appears. Each decision has an ID that also appears in the code. Every change is logged with the original value, and the run prints a fingerprint of the result, so both of us can confirm we get identical data.

**Result:** 103,790 rows in 5 tables, holding 294,856 values. 288,061 of them (97.7%) are original, 450 are repaired and 6,345 are estimates, which the application marks as such.

### 3.3 Entity resolution

**Countries.** Datasets 1, 2 and 5 spell country names in 260 ways. Each method sees only what the one before it could not match: exact text (198 names), text without capitals, accents and punctuation (16), the same words in another order, such as "Korea, Republic of" (7), a list we wrote by hand (31), and 3-gram Jaccard similarity of at least 0.45 (4). Four spellings of Northern Cyprus and Somaliland have no ISO code and were removed. If a new spelling appears, the run stops instead of losing its data silently.

The hand list runs before similarity because similarity alone is unsafe. Jaccard matches "Falkland Islands" to "Åland Islands" (0.62) more strongly than "United States" to its ISO name (0.50), so no threshold separates right from wrong. "Iran" is one edit from "Iraq", so edit distance cannot decide either. And "Ivory Coast" shares almost no letters with "Côte d'Ivoire".

**Cities.** A key on (country, name) only compares text. It cannot see that "Ixtapa Zihuatanejo" and "Zihuatanejo" are one town, and it cannot tell which "Manhattan" is meant. We matched every city to a GeoNames place in the same country, by its name or one of its other names. 4,870 cities matched, 31 more by a list checked by hand, and 40 villages found no place. `City.geonames_id` is `UNIQUE`, so the database refuses one place twice, and the duplicate town was merged. When several places fit, a town beats a district of a bigger place, so "Salamanca" is the Spanish city and not a district of Madrid. The second source also exposed an error: the city file writes both Congos as "Congo", which put Kinshasa in the wrong country. Four such cities were moved.

### 3.4 Inconsistent and wrong data

- **Inclusion dependency.** Every row must belong to a country in `Country`. The World Bank files also hold 49 groups, such as "Arab World", and the climate file 29 places outside our list. They have no country to belong to, so they were deleted.
- **Functional dependency.** `country, year → life expectancy` must give one value, but the WHO and World Bank values differ by more than 3 years in 420 of 2,928 cases. We kept the World Bank value, because it is closer to the official WHO figures (an average difference of 1.24 years, against 1.82).
- **Wrong values.** The WHO adult mortality column lost digits in places: Afghanistan reads 316, **3**, 295 in three years. A value below a third of the country's median is flagged. A city price is flagged when it is more than 10 times above or below the country's median (with a wider limit when a country has few cities), unless many people reported it. This caught internet for $485,992 a month. Two doctor counts were flagged by hand. Each flagged value was emptied and then refilled by the next step where possible (update repair): 450 were repaired and 36 stayed empty.

**Checked against an answer key.** Every adult mortality value we flagged was wrong by more than 50% in the official WHO data, and the repairs cut the average error from 179.1 to 30.6 deaths per 1,000. The rule misses 93 wrong values, which remain. **Not every outlier is an error:** Rwanda's life expectancy of 12.2 in 1994 is the genocide, and a $0 bus ticket is real in Luxembourg, so neither is flagged.

### 3.5 Missing values

We filled gaps with **KNN imputation**: a missing value becomes the average of its nearest neighbours. We chose the neighbours by hiding 10% of the known values and measuring how far each method's estimates were from the truth:

| Neighbours | Internet users (% points off) | Unemployment (% points off) |
|---|---|---|
| None: the overall mean | 28.7 | 4.48 |
| Other countries with similar GDP and life expectancy | 5.0 | 3.28 |
| **The same country's 3 nearest years, at most 3 years away** | **1.9** | **0.55** |

This filled 6,026 yearly values. Only original values serve as neighbours, so an estimate is never built on another estimate. For city rents, the neighbours are the 5 most similar cities in the same country, by Euclidean distance over their other prices (18% off, against 26% for the country median). This filled 319 rents. Other prices were left empty, because KNN was no better than the median there.

**What we did not fill.** Happiness is the indicator users compare most, so it must be a real survey result. 53 countries have none. Estimating it from their other indicators was off by only 0.55 points on average, but moved countries 14 places in the ranking, so we left it empty. For the same reason, the ranking accepts a country that lacks one indicator, instead of inventing a value.

### 3.6 Selection bias

Keeping only complete rows would have been easy, but it would cut 2005–2020 from 3,469 rows to 957, and from 217 countries to 121: those with the best statistics, so any ranking would flatter the world. We kept incomplete rows instead. The ranking shows how many countries were compared on each indicator, and lists every country it could not rank, with the reason.

## 4. Database design

![Figure 2. ER diagram. Region, Country and City are entities; CountryYear and Climate are weak entities of Country; a city can be a borough of another city.](images/er_diagram.svg)

| Table | One row is | Primary key | Foreign keys | Rows |
|---|---|---|---|---|
| `Region` | A part of the world, such as Western Asia | `region_id` | | 17 |
| `Country` | A country or territory | `iso3` | `region_id` | 217 |
| `CountryYear` | A country in one year: 16 indicators | `(iso3, year)` | `iso3` | 7,576 |
| `Climate` | A country in one month: temperature and rain | `(iso3, year, month)` | `iso3` | 91,140 |
| `City` | A city: 7 prices and its GeoNames place | `city_id` | `iso3`, `part_of` | 4,840 |

**Normal form.** The functional dependencies are `region_id → name, continent`; `iso3 → name, region_id`; `iso3, year → the 16 indicators`; `iso3, year, month → temperature, rainfall`; and `city_id → name, iso3, prices, …`. In each table the left side of every dependency is a key, so all five tables are in BCNF. We first split the indicators into four tables by topic, but they shared one key and almost every query joined them again, so we merged them. The cost is NULLs in years without a happiness survey.

**Constraints.** Primary and foreign keys, `NOT NULL` and `UNIQUE` (a country name, a city's GeoNames place). A `CHECK` gives the valid range of every indicator and price, and another forbids survey answers without a happiness score. Rows that belong to a country follow it (`ON DELETE CASCADE`, `ON UPDATE CASCADE`), while a region that still has countries cannot be deleted. A test tries to break each rule.

**Indexes.** The primary keys start with the country, so they suit questions about one country. Ranking and searching ask about all countries in one year or one month, so we added three indexes, and measured each query with and without them (median of 25 runs, `sql/index_timing.py`):

| Index | Query | Without | With |
|---|---|---|---|
| `CountryYear(year)` | Countries that cannot be ranked in 2023 | 11.4 ms | 3.4 ms |
| `Climate(month, year)` + `CountryYear(year)` | Countries with a mild, dry January | 2.7 ms | 1.3 ms |
| `City(rent_center)` | Cities with rent up to $150 | 1.1 ms | 0.75 ms |

The ranking gains less (64 to 56 ms), because most of its time goes to comparing countries with each other. For rents up to $800, which covers most cities, PostgreSQL correctly reads the whole table instead.

## 5. Representative SQL queries

**Ranking by the user's priorities.** `YearlyValue` is a view with one row per country, year and indicator. Its `signed_value` negates the indicators where lower is better, such as homicides, so that "at least as good" is always `>=`. A self-join counts, for each value, how many countries are equal or worse:

```sql
SELECT a.iso3, a.indicator, COUNT(*) AS equal_or_worse
FROM ranked a
JOIN ranked b ON b.indicator = a.indicator
             AND b.signed_value <= a.signed_value
GROUP BY a.iso3, a.indicator;
```

Subtracting the countries with the same value leaves the countries that are worse, which gives the points: `100 × worse / (countries − 1)`. `GROUP BY iso3` with `HAVING` keeps the countries that lack at most one chosen indicator, and a country's rank is one more than the number of higher scores, so equal scores share a rank. For 2023, with equal importance for happiness, freedom, GDP, life expectancy, homicides and unemployment, 136 countries are ranked: Kuwait (89.2), Norway (88.2) and the United Arab Emirates (87.0) lead. 35 of them lack one indicator, most often homicides, and the other 81 countries are listed with what they lack.

**Safe countries with a mild, dry January.** It joins four tables and filters the groups by their 10-year average. It returns 10 countries, among them Morocco, Oman and Hong Kong.

```sql
SELECT c.name, r.name, AVG(m.temperature), AVG(m.rainfall)
FROM Country c
JOIN Region r       ON r.region_id = c.region_id
JOIN CountryYear cy ON cy.iso3 = c.iso3 AND cy.year = 2022
JOIN Climate m      ON m.iso3 = c.iso3 AND m.year BETWEEN 2013 AND 2022
WHERE cy.homicide_rate <= 2 AND m.month = 1
GROUP BY c.iso3, r.region_id
HAVING AVG(m.temperature) BETWEEN 10 AND 20 AND AVG(m.rainfall) <= 60;
```

**Other queries.**

- **Cities:** what is left of a salary after rent, utilities and internet, and the city a borough belongs to (`City` joined with itself).
- **Compare:** each country next to its region's average, with outer joins that keep missing values.
- **Trends:** the region's leading country in each year, found with `>= ALL`.
- **Countries:** the number of cities per country, where `COUNT(city_id)` gives 0 for a country without cities, while `COUNT(*)` would give 1.
- **Similar:** the five most similar countries, by a self-join on standardised values.

The SQL avoids window functions and other features the course did not teach, and a test checks this. 97 automated tests check the cleaning, the constraints, every query, by computing its answer again in Python, and every API endpoint.
