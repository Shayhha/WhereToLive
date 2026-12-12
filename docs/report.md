# WhereToLive: Data Management project report

> **Working draft.** Updated after each step in the [spec](spec.md#10-work-order). Limit: 5 pages.
>
> | Section | State |
> |---|---|
> | 1. Application overview | Planned features only; update when the app exists |
> | 2. Data sources | Drafted with links; two licenses unclear |
> | 3. Data management challenges | Written, with numbers from the cleaning pipeline |
> | 4. Database design | Drafted; ER diagram image to add |
> | 5. Representative SQL queries | Written |
>
> Remove this box before submission.

## 1. Application overview

WhereToLive helps a user decide where to live. The user chooses what matters to them, such as income, health, safety or happiness, and receives a ranking based on public data for 217 countries and territories between 1990 and 2024. Happiness scores exist for 164 of them, from 2005. The application also searches for countries by indicators and climate, finds affordable cities, compares countries side by side, shows trends over time and finds similar countries.

The user sets the importance of each indicator from 0 to 5. Each value becomes 0–100 points, the percentage of ranked countries it is at least as good as, and the score is the weighted average of the points. Every result also shows the real values, and countries without data for a chosen indicator are listed separately.

*To add: one screenshot and a sentence on the architecture.*

## 2. Data sources

| Dataset | Used for | Size |
|---|---|---|
| [World Happiness Report history](https://www.kaggle.com/datasets/jainaru/world-happiness-report-2024-yearly-updated) (Kaggle) | Happiness and three survey indicators | 2,363 rows, 2005–2023 |
| [WHO Life Expectancy](https://www.kaggle.com/datasets/kumarajarshi/life-expectancy-who) (Kaggle) | Adult mortality | 2,938 rows, 2000–2015 |
| [World Bank indicators](https://data.worldbank.org/) (API, CC BY 4.0) | 11 indicators on economy, health, education, safety and internet use | 11 files, 1960–2025 |
| [World Bank Climate Knowledge Portal](https://climateknowledgeportal.worldbank.org/) (API, based on [CRU TS 4.10](https://crudata.uea.ac.uk/cru/data/hrg/cru_ts_4.10/)) | Monthly temperature and rain | 246 country codes, 1901–2025 |
| [Global Cost of Living](https://www.kaggle.com/datasets/mvieira101/global-cost-of-living) (Kaggle, from Numbeo) | Seven prices per city, 2022 | 4,956 cities |
| [ISO 3166 country list](https://github.com/lukes/ISO-3166-Countries-with-Regional-Codes) (GitHub, CC BY-SA 4.0) | Country codes and regions | 249 countries |
| [World Happiness Report 2015–2019](https://www.kaggle.com/datasets/unsdsn/world-happiness) (Kaggle) | Additional country-name spellings | 5 files |
| [WHO Global Health Observatory](https://www.who.int/data/gho) (official API) | Checking our repairs only | 4,440 rows per indicator |
| [GeoNames](https://www.geonames.org/) (CC BY 4.0) | One place per city, its coordinates, and the city a borough belongs to | 237,779 places |

The integrated database has 103,790 rows in five tables. They hold 294,856 values: 288,061 original, 450 repaired and 6,345 imputed.

The yearly happiness reports publish three-year averages, while the history file holds single-year scores. We confirmed this by recomputing the averages, and used the yearly files for names only.

## 3. Data management challenges

The cleaning runs in a fixed order: match names, remove rows that are not countries, find wrong values, then fill gaps. Errors come before gaps so that a wrong value is never used to fill another.

| Source | Main problems | Rows before → after |
|---|---|---|
| Happiness history | Country names, a few missing answers | 2,363 → 2,359 |
| WHO (Kaggle) | Country names, 479 values with lost digits | 2,928 → 2,897 |
| World Bank | 49 groups mixed with countries, gaps | 7,560 → 7,560 |
| Climate | Different code for Kosovo, 29 places out of scope | 91,140 → 91,140 |
| City prices | Country names, one town twice, cities in the wrong country, impossible prices, gaps | 4,956 → 4,840 |

### 3.1 Entity resolution

The happiness, WHO and city files contain 260 spellings of country names. We matched them to ISO codes in stages: exact text (198), normalised text (16), sorted words (7), a manual list (31), and 3-gram Jaccard similarity of at least 0.45 (4). Four spellings of territories without an ISO code were excluded.

String similarity alone was unsafe. "Iran" is one edit from "Iraq", and Jaccard matches "Falkland Islands" to "Åland Islands" (0.62) more strongly than "United States" to its full name (0.50). No threshold separates the two, so the manual list runs before Jaccard. It is also needed for names such as "Ivory Coast", which shares too few letters with "Côte d'Ivoire".

Cities need more than a key on (country, name), which only compares text: "Ixtapa Zihuatanejo" and "Zihuatanejo" are one town, and "Manhattan" is both a borough of New York and a town in Kansas. We matched every city to a place in GeoNames, which gives each place an id, its other names and its population; 4,905 of 4,945 cities found a place. `City.geonames_id` is `UNIQUE`, so the database refuses one place twice, and the town listed twice was merged. When several places share a name, a town beats a district of a bigger place, so "Salamanca" is the Spanish city and not a district of Madrid. Manhattan's prices are a small town's, so a reviewed list sends it to Kansas. Edit distance proposed matches for misspellings such as "Courbevoic", but 5 of its 23 were wrong (Gwacheon is not Hwacheon), so a person checked each. The second source also exposed an error: the city file writes both Congos as "Congo", so Kinshasa had been put in the Republic of the Congo. Four such cities were moved to their real country.

### 3.2 Inconsistent data

- **Inclusion dependency.** The World Bank files mix countries with 49 groups such as "Arab World". These violate the inclusion dependency from each data table to `Country[iso3]` and were deleted.
- **Functional dependency.** `country, year → life expectancy` is violated between sources: WHO and World Bank values differ by more than 3 years in 420 of 2,928 pairs. We kept the World Bank value, which is closer to the official WHO figures (average difference 1.24 years, against 1.82).
- **Erroneous values.** Some adult mortality values have lost digits, for example 316, 3, 295 in consecutive years. We flagged values below a third of the country's median. For city prices we flagged values more than 10 times away from the country's median, with a wider limit for countries with few cities, but never in a city with enough reports. Two values for doctors per 1,000 people were flagged by hand. This caught internet for $485,992 a month. Of 486 flagged values, 450 were repaired by update, keeping the original. The other 36 could not be filled reliably and were left empty.

We checked the adult mortality rule against official WHO data. Every flagged value was wrong by more than 50%. The 448 repaired values went from an average error of 179.1 to 30.6. The rule misses 93 wrong values, which remain in the database.

Not every outlier is an error. Rwanda's life expectancy of 12.2 in 1994 reflects the genocide, so we did not apply the rule to World Bank data. A transport ticket of $0 is also real in some places, such as Luxembourg.

### 3.3 Missing values

We used KNN imputation. For yearly values, the neighbours are the same country's closest years (k = 3, at most 3 years away). We chose them by hiding 10% of the known values and comparing average errors:

| Method | Internet users (%) | Unemployment (%) |
|---|---|---|
| Overall mean | 28.7 | 4.48 |
| KNN on GDP, life expectancy and year | 5.0 | 3.28 |
| **KNN on the same country's nearest years** | **1.9** | **0.55** |

When whole 3-year blocks were hidden, the errors rose to 2.8 and 0.86. This filled 6,026 yearly values, 7.1% of them. For 1,702 of them, past the end of a country's data, the near years lie on one side only, so we use just the nearest: for internet users it is 2.7 points off, against 3.5 for the average of three. Without these fills, the Balanced preset could rank 65 countries in 2023 instead of 101. We did not impute happiness scores or inflation, where the method was barely better than the mean.

For city rents, the neighbours are the 5 closest cities of the same country, by Euclidean distance over the other prices. This was about 18% off, against 26% for the country median. When a city had no rent and no salary at all, KNN was no better than the median, so we fill a rent only if the city's other rent is known (319 values). All other gaps were left empty.

53 of the 217 countries have no happiness score in any year. We tested estimating them with KNN on GDP, life expectancy, unemployment and internet use. The average error was 0.55 points, but the typical ranking error was 14 places, so we left them empty and made happiness an optional indicator.

### 3.4 Selection bias

Keeping only country-years with a happiness score and all World Bank indicators would have cut 2005–2020 from 3,469 rows to 957, and from 217 countries to 121. We kept incomplete rows, and the application lists countries it cannot rank together with the reason.

## 4. Database design

| Table | One row is | Primary key | Foreign key | Rows |
|---|---|---|---|---|
| `Region` | A part of the world | `region_id` | | 17 |
| `Country` | A country or territory | `iso3` | `region_id` | 217 |
| `CountryYear` | A country in one year, with 16 indicators | `(iso3, year)` | `iso3` | 7,576 |
| `Climate` | A country in one month: temperature, rain | `(iso3, year, month)` | `iso3` | 91,140 |
| `City` | A city, with 7 prices and its GeoNames place | `city_id` | `iso3`, `part_of` | 4,840 |

*To add: the ER diagram in the lecture's notation, exported as an image.*

`CountryYear` and `Climate` are weak entities of `Country`. The dependencies are `iso3 → country, region`; `region → continent`; `iso3, year → indicators`; `iso3, year, month → temperature, rainfall`; and `iso3, city → prices`. Each gives one table, and all five are in BCNF. We first split the yearly indicators into four tables by topic, but they shared one key and most queries had to join them again, so we merged them. The cost is NULLs in years without a happiness survey.

Integrity is enforced with primary and foreign keys, `NOT NULL`, `UNIQUE`, and a `CHECK` on the valid range of every indicator and price. A further `CHECK` prevents survey answers without a happiness score. NULL means that no data exists. Rows that belong to a country follow it: deleting the country deletes them, and changing its code changes it everywhere (`ON DELETE CASCADE`, `ON UPDATE CASCADE`). A region that still has countries cannot be deleted. A test tries each of these rules against the database.

The keys of `CountryYear` and `Climate` start with the country, while ranking and searching read all countries at one time. We therefore added indexes on `CountryYear(year)`, `Climate(month, year)` and `City(rent_center)`. Measured with `python sql/index_timing.py` (median of 25 runs), the climate search went from 2.7 to 1.3 ms, the list of countries that cannot be ranked from 11.4 to 3.4 ms, and a search for rents up to $150 from 1.1 to 0.75 ms. The ranking gained little (64 to 56 ms), because most of its time goes to comparing countries with each other. An index on `Country(region_id)` was ignored by PostgreSQL, because the table has only 217 rows, so we left it out.

## 5. Representative SQL queries

**Ranking by the user's priorities.** Each chosen indicator becomes 0–100 points, the share of ranked countries that a country is at least as good as. A self-join counts them: every value is joined to the values of the same indicator that are equal or worse. `YearlyValue` is a view with one row per country, year and indicator; its `signed_value` turns around the indicators where lower is better, so one comparison serves all. `ranked` holds the chosen values of the countries that have every chosen indicator, found with `GROUP BY` and `HAVING`.

```sql
SELECT a.iso3, a.indicator, COUNT(*) AS equal_or_worse
FROM ranked a
JOIN ranked b ON b.indicator = a.indicator
             AND b.signed_value <= a.signed_value
GROUP BY a.iso3, a.indicator;
```

The score is the weighted average of the points, 100 × Σ(importance × equal_or_worse) / (ranked countries × Σ importance), and a country's rank is one more than the number of countries with a higher score. Dividing only once keeps equal scores exactly equal, so tied countries share a rank. The window functions we tried first computed in floating point and split six such ties.

With equal importance for happiness, freedom, GDP, life expectancy, homicides and unemployment, 101 countries can be ranked. Kuwait (88.4), Norway (88.1) and the United Arab Emirates (86.3) lead. The other 116 are listed with the indicators they lack.

**Safe countries with a mild, dry January.** Joins four tables and filters groups by their 10-year average. It returns 10 countries, among them Morocco, Oman and Hong Kong.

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

**Other queries.** What is left of a salary after rent, utilities and internet in each city, with the city a borough belongs to (`City` joined with itself); a country next to its region's average, with outer joins that keep missing values; the region's leading country each year, a witness found with `>= ALL`; the number of cities per country, where `COUNT(city_id)` gives 0 for a country without cities and `COUNT(*)` would give 1; and the five most similar countries, by a self-join on standardised values. We checked every query by computing its answer again in Python.
