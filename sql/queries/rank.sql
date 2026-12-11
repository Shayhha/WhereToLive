-- Rank countries by what matters to the user.
--   weights    importance per indicator, such as {"happiness": 5, "homicide_rate": 3}
--   year
--   region_id  show only this region, or NULL for all. Ranks stay world ranks.
--
-- Points are the share of ranked countries that a country is at least as good as, 0 to 100.
-- The score is the average of the points, weighted by importance. Only countries with every
-- chosen indicator are ranked; not_ranked.sql lists the others with what they lack.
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
complete AS (  -- the countries we can rank: they have every chosen indicator
  SELECT iso3
  FROM chosen
  GROUP BY iso3
  HAVING COUNT(*) = (SELECT COUNT(*) FROM weight)
),
ranked AS (  -- the chosen values of those countries
  SELECT *
  FROM chosen
  WHERE iso3 IN (SELECT iso3 FROM complete)
),
points AS (  -- for every value: how many ranked countries are equal or worse. A self-join
             -- with GROUP BY, the unnested form of a correlated COUNT subquery.
  SELECT a.iso3, a.indicator, a.value, a.importance, COUNT(*) AS equal_or_worse
  FROM ranked a
  JOIN ranked b ON b.indicator = a.indicator AND b.signed_value <= a.signed_value
  GROUP BY a.iso3, a.indicator, a.value, a.importance
),
score AS (  -- points = 100 * equal_or_worse / ranked countries, and the score is their weighted
            -- average. Dividing once, at the end, keeps equal scores exactly equal.
  SELECT p.iso3,
         100.0 * SUM(p.importance * p.equal_or_worse) / (n.countries * SUM(p.importance)) AS score,
         jsonb_object_agg(p.indicator, jsonb_build_object(
           'value', p.value, 'points', ROUND(100.0 * p.equal_or_worse / n.countries, 1))) AS details
  FROM points p, (SELECT COUNT(*) AS countries FROM complete) n
  GROUP BY p.iso3, n.countries
)
SELECT 1 + (SELECT COUNT(*) FROM score better WHERE better.score > s.score) AS rank,  -- ties share a rank
       c.iso3, c.name AS country, r.name AS region,
       ROUND(s.score, 1) AS score, s.details
FROM score s
JOIN Country c ON c.iso3 = s.iso3
JOIN Region r ON r.region_id = c.region_id
WHERE %(region_id)s::int IS NULL OR r.region_id = %(region_id)s::int
ORDER BY rank, c.name;
