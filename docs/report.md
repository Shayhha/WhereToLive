# WhereToLive: Data Management project report

> **Working draft.** Updated after each step in the [spec](spec.md#10-work-order). Limit: 5 pages.
>
> | Section | State |
> |---|---|
> | 1. Application overview | Planned features only; update when the app exists |
> | 2. Data sources | Drafted; three licenses to confirm |
> | 3. Data management challenges | Drafted with trial numbers; replace with the pipeline's log |
> | 4. Database design | Drafted; ER diagram image to add, index results to measure again |
> | 5. Representative SQL queries | Not started |
>
> Remove this box before submission.

## 1. Application overview

WhereToLive helps a user compare countries by quality of life. The user chooses what matters to them, such as income, health, safety or happiness, and receives a ranking based on public data for 217 countries and territories between 1990 and 2024. Happiness scores exist for 164 of them, from 2005. The application also compares countries side by side, shows trends over time, finds similar countries, and searches for countries that meet chosen limits.

The user sets the importance of each indicator from 0 to 5. Each value becomes 0–100 points, the percentage of ranked countries it is at least as good as, and the score is the weighted average of the points. Every result also shows the real values, and countries without data for a chosen indicator are listed separately.

*To add: one screenshot and a sentence on the architecture.*

## 2. Data sources

| Dataset | Used for | Size |
|---|---|---|
| World Happiness Report history (Kaggle) | Happiness and four survey indicators | 2,363 rows, 2005–2023 |
| WHO Life Expectancy (Kaggle) | Adult mortality, expected schooling | 2,938 rows, 2000–2015 |
| World Bank indicators (API) | 19 indicators on economy, health, education, safety and living conditions | 19 files, 1960–2025 |
| ISO 3166 country list (GitHub) | Country codes and regions | 249 countries |
| World Happiness Report 2015–2019 (Kaggle) | Additional country-name spellings | 5 files |
| WHO Global Health Observatory (official API) | Checking our repairs only | 4,440 rows per indicator |

The integrated database has 25,248 rows in six tables. They hold 130,725 values for 26 indicators: 120,066 original, 463 repaired and 10,196 imputed.

The yearly happiness reports publish three-year averages, while the history file holds single-year scores. We confirmed this by recomputing the averages, and used the yearly files for names only.

## 3. Data management challenges

### 3.1 Entity resolution

The happiness and WHO files contain 228 spellings of country names. We matched them to ISO codes in stages: exact text (185), normalised text (6), sorted words (6), 3-gram Jaccard similarity of at least 0.45 (3), and a manual list (24). Four spellings of territories without an ISO code were excluded.

Edit distance alone was unsafe: "Iran" is one edit from "Iraq", and the closest name to "South Korea" is "South Africa". Names such as "Ivory Coast" share too few letters with "Côte d'Ivoire" for any string measure, which is why a manual list was needed.

### 3.2 Inconsistent data

- **Inclusion dependency.** The World Bank files mix countries with 50 groups such as "Arab World". These violate the inclusion dependency from each data table to `Country[iso3]` and were deleted.
- **Functional dependency.** `country, year → life expectancy` is violated between sources: WHO and World Bank values differ by more than 3 years in 420 of 2,928 pairs. We kept the World Bank value, which is closer to the official WHO figures (average difference 1.24 years, against 1.82).
- **Erroneous values.** Some adult mortality values have lost digits, for example 316, 3, 295 in consecutive years. We flagged values below a third of the country's median, and impossible zeros in schooling and education spending. Of 508 flagged values, 463 were repaired by update, keeping the original, and 45 had no close neighbour and were left empty.

We checked the adult mortality rule against official WHO data. Every flagged value was wrong by more than 50%. The 448 repaired values went from an average error of 179.1 to 30.8. The rule misses 93 wrong values, which remain in the database.

Not every outlier is an error. Rwanda's life expectancy of 12.2 in 1994 reflects the genocide, so we did not apply the rule to World Bank data.

### 3.3 Missing values

We used KNN imputation. Neighbours are the same country's closest years (k = 3, at most 3 years away). We chose them by hiding 10% of the known values and comparing average errors:

| Method | Education spending (% of GDP) | Internet users (%) |
|---|---|---|
| Overall mean | 1.47 | 28.7 |
| KNN on GDP, life expectancy and year | 1.18 | 5.0 |
| **KNN on the same country's nearest years** | **0.35** | **1.9** |

When whole 3-year blocks were hidden, the errors rose to 0.51 and 3.0. In total 10,196 values were imputed, 7.8% of the database. We did not impute happiness scores, inflation (the method was barely better than the mean) or income inequality (invented values would outnumber real ones). Gaps with no close neighbour were left empty.

53 of the 217 countries have no happiness score in any year. We tested estimating them with KNN on GDP, life expectancy, unemployment and internet use. The average error was 0.55 points, but the typical ranking error was 14 places, so we left them empty and made happiness an optional indicator.

### 3.4 Selection bias

Keeping only country-years with a happiness score and all World Bank indicators would have cut 2005–2020 from 3,469 rows to 546, and from 217 countries to 79. We kept incomplete rows, and the application lists countries it cannot rank together with the reason.

## 4. Database design

| Table | One row is | Columns | Rows |
|---|---|---|---|
| `Region` | A part of the world | name, continent | 17 |
| `Country` | A country or territory | name, region | 217 |
| `Happiness` | A country's survey in one year | score, social support, freedom, generosity, corruption | 2,359 |
| `Economy` | A country's economy in one year | population, GDP per person, unemployment, inflation, Gini | 7,560 |
| `Health` | A country's health in one year | life expectancy, infant and adult mortality, health spending, physicians, clean water, sanitation, air pollution | 7,560 |
| `Society` | A country's society in one year | schooling, education spending, secondary and tertiary enrolment, homicides, women in parliament, internet users, electricity | 7,535 |

*To add: the ER diagram in the lecture's notation, exported as an image.*

The four yearly tables are weak entities of `Country`, with the key `(iso3, year)`. The dependencies are `iso3 → country, region`; `region → continent`; and `iso3, year → all indicators`. 3NF synthesis gives `Region`, `Country` and one yearly table, all in BCNF. We split the yearly table by topic to keep it readable, and because happiness surveys cover fewer countries and years. The four parts share one key, so they can be joined back without loss.

Integrity is enforced with primary and foreign keys, `NOT NULL`, `UNIQUE` names, and a `CHECK` on the valid range of every indicator. NULL means that no data exists.

Ranking reads all countries in one year, while the primary key starts with the country. We therefore indexed `year` in each yearly table. In a test with the trial data this cut the ranking query from 2.5 to 1.3 ms and a filter on GDP from 0.74 to 0.11 ms. An index on `Country(region_id)` was ignored by PostgreSQL, because the table has only 217 rows, so we left it out.

*To update: measure again on the final database.*

## 5. Representative SQL queries

*To add after step 5: the weighted ranking, the search with limits, country against region average, and similar countries.*
