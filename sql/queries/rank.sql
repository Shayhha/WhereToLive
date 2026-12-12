-- Rank countries by what matters to the user.
--   weights    importance per indicator, such as {"happiness": 5, "homicide_rate": 3}
--   year
--   region_id  show only this region, or NULL for all. Ranks stay world ranks.
--
-- For every chosen indicator a country gets a score from 0 to 100: 100 for the best country,
-- 0 for the worst, and the others in between by their place in the order. Its total is the
-- average of those scores, weighted by importance, so it is also 0 to 100.
-- A country may lack one of the chosen indicators: it is then scored on the others, and
-- "missing" says which one. With only one indicator chosen, it must have it. not_ranked.sql
-- lists the countries that lack more.
-- Each part below is a subquery in FROM that WITH gives a name, so it can be used twice.
WITH weight AS (  -- the user's choice. Population is shown, but never ranked.
  SELECT key AS indicator, value::numeric AS importance
  FROM jsonb_each_text(%(weights)s::jsonb)
  WHERE value::numeric > 0 AND key <> 'population'
),
chosen AS (  -- every chosen value of that year
  SELECT y.iso3, y.indicator, y.value, y.signed_value, w.importance
  FROM YearlyValue y
  JOIN weight w ON w.indicator = y.indicator
  WHERE y.year = %(year)s
),
enough AS (  -- the countries we can rank: they lack at most one chosen indicator
  SELECT iso3
  FROM chosen
  GROUP BY iso3
  HAVING COUNT(*) >= (SELECT GREATEST(COUNT(*) - 1, 1) FROM weight)
),
ranked AS (  -- the chosen values of those countries
  SELECT *
  FROM chosen
  WHERE iso3 IN (SELECT iso3 FROM enough)
),
counted AS (  -- how many ranked countries have each indicator
  SELECT indicator, COUNT(*) AS countries
  FROM ranked
  GROUP BY indicator
),
ties AS (  -- how many share each value
  SELECT indicator, signed_value, COUNT(*) AS equal
  FROM ranked
  GROUP BY indicator, signed_value
),
places AS (  -- for every value: how many ranked countries are equal or worse. A self-join
             -- with GROUP BY, the unnested form of a correlated COUNT subquery.
  SELECT a.iso3, a.indicator, a.value, a.signed_value, a.importance, COUNT(*) AS equal_or_worse
  FROM ranked a
  JOIN ranked b ON b.indicator = a.indicator AND b.signed_value <= a.signed_value
  GROUP BY a.iso3, a.indicator, a.value, a.signed_value, a.importance
),
points AS (  -- 0 to 100 on one indicator: 100 for the best, 0 for the worst.
             -- worse = equal or worse - equal; better = all - equal or worse.
             -- When only one country has the indicator, it is the best: 100.
  SELECT p.iso3, p.indicator, p.value, p.importance, n.countries,
         n.countries - p.equal_or_worse AS better,
         COALESCE(100.0 * (p.equal_or_worse - t.equal) / NULLIF(n.countries - 1, 0), 100)
           AS indicator_score
  FROM places p
  JOIN counted n ON n.indicator = p.indicator
  JOIN ties t ON t.indicator = p.indicator AND t.signed_value = p.signed_value
),
score AS (  -- the weighted average, rounded as it is shown, so equal scores share a rank
  SELECT iso3,
         ROUND(SUM(importance * indicator_score) / SUM(importance), 1) AS score,
         jsonb_object_agg(indicator, jsonb_build_object(
           'value', value, 'score', ROUND(indicator_score, 0),
           'place', better + 1, 'of', countries)) AS details
  FROM points
  GROUP BY iso3
)
SELECT 1 + (SELECT COUNT(*) FROM score better WHERE better.score > s.score) AS rank,
       c.iso3, c.name AS country, r.name AS region, s.score, s.details,
       (SELECT ARRAY_AGG(w.indicator ORDER BY w.indicator)  -- NULL when nothing is missing
        FROM weight w
        WHERE NOT EXISTS (SELECT 1 FROM ranked x WHERE x.iso3 = s.iso3 AND x.indicator = w.indicator)
       ) AS missing
FROM score s
JOIN Country c ON c.iso3 = s.iso3
JOIN Region r ON r.region_id = c.region_id
WHERE %(region_id)s::int IS NULL OR r.region_id = %(region_id)s::int
ORDER BY rank, c.name;
