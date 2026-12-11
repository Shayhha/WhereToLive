-- The 5 countries most similar to the chosen one in one year.
--   iso3, year
--
-- Euclidean distance over four indicators. Each is standardised first (mean 0, deviation 1),
-- so that GDP in dollars does not outweigh the others. Countries that lack a value are left out.
WITH complete AS (  -- the countries with all four values in that year
  SELECT iso3, gdp_per_person, life_expectancy, unemployment, internet_users
  FROM CountryYear
  WHERE year = %(year)s
    AND gdp_per_person IS NOT NULL AND life_expectancy IS NOT NULL
    AND unemployment IS NOT NULL AND internet_users IS NOT NULL
),
mean AS (
  SELECT AVG(gdp_per_person) AS gdp, AVG(life_expectancy) AS life,
         AVG(unemployment) AS work, AVG(internet_users) AS net
  FROM complete
),
deviation AS (  -- standard deviation: the typical distance from the mean
  SELECT SQRT(SUM(POWER(c.gdp_per_person  - m.gdp,  2)) / (COUNT(*) - 1)) AS gdp,
         SQRT(SUM(POWER(c.life_expectancy - m.life, 2)) / (COUNT(*) - 1)) AS life,
         SQRT(SUM(POWER(c.unemployment    - m.work, 2)) / (COUNT(*) - 1)) AS work,
         SQRT(SUM(POWER(c.internet_users  - m.net,  2)) / (COUNT(*) - 1)) AS net
  FROM complete c, mean m
),
standardised AS (
  SELECT c.iso3, c.gdp_per_person, c.life_expectancy, c.unemployment, c.internet_users,
         (c.gdp_per_person  - m.gdp)  / d.gdp  AS z_gdp,
         (c.life_expectancy - m.life) / d.life AS z_life,
         (c.unemployment    - m.work) / d.work AS z_work,
         (c.internet_users  - m.net)  / d.net  AS z_net
  FROM complete c, mean m, deviation d
)
SELECT c.iso3, c.name AS country,
       ROUND(SQRT(POWER(o.z_gdp - me.z_gdp, 2) + POWER(o.z_life - me.z_life, 2)
                + POWER(o.z_work - me.z_work, 2) + POWER(o.z_net - me.z_net, 2)), 2) AS distance,
       o.gdp_per_person, o.life_expectancy, o.unemployment, o.internet_users
FROM standardised me
JOIN standardised o ON o.iso3 <> me.iso3
JOIN Country c ON c.iso3 = o.iso3
WHERE me.iso3 = %(iso3)s
ORDER BY distance, c.name
LIMIT 5;
