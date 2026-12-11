-- The 5 countries most similar to the chosen one in one year.
--   iso3, year
--
-- Euclidean distance over four indicators. Each is standardised first (mean 0, deviation 1),
-- so that GDP in dollars does not outweigh the others. Countries that lack a value are left out.
WITH standardised AS (
  SELECT iso3, gdp_per_person, life_expectancy, unemployment, internet_users,
         (gdp_per_person  - AVG(gdp_per_person)  OVER ()) / STDDEV(gdp_per_person)  OVER () AS z_gdp,
         (life_expectancy - AVG(life_expectancy) OVER ()) / STDDEV(life_expectancy) OVER () AS z_life,
         (unemployment    - AVG(unemployment)    OVER ()) / STDDEV(unemployment)    OVER () AS z_work,
         (internet_users  - AVG(internet_users)  OVER ()) / STDDEV(internet_users)  OVER () AS z_net
  FROM CountryYear
  WHERE year = %(year)s
    AND gdp_per_person IS NOT NULL AND life_expectancy IS NOT NULL
    AND unemployment IS NOT NULL AND internet_users IS NOT NULL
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
