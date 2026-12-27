-- Run after the notebook has created remittance_prices.db.
-- Averages use transparent quotes only, as the World Bank does.

-- Q1. Average cost by country, 2024 onward
SELECT c.country, COUNT(*) AS quotes,
       ROUND(AVG(q.cost_pct_200), 2) AS avg_cost_200,
       ROUND(AVG(q.cost_pct_500), 2) AS avg_cost_500
FROM quotes q
JOIN countries c ON c.country_id = q.country_id
JOIN periods p   ON p.period_id  = q.period_id
WHERE q.transparent = 'yes' AND p.year >= 2024
GROUP BY c.country
ORDER BY avg_cost_200;

-- Q2. Cheapest providers, 2024 onward, at least 10 quotes
SELECT pr.provider, COUNT(*) AS quotes,
       COUNT(DISTINCT q.country_id) AS countries,
       ROUND(AVG(q.cost_pct_200), 2) AS avg_cost_200
FROM quotes q
JOIN providers pr ON pr.provider_id = q.provider_id
JOIN periods p    ON p.period_id    = q.period_id
WHERE q.transparent = 'yes' AND p.year >= 2024
GROUP BY pr.provider
HAVING COUNT(*) >= 10
ORDER BY avg_cost_200;

-- Q3. Yearly average cost and share of quotes at or below the UN 3% target
SELECT p.year, COUNT(*) AS quotes,
       ROUND(AVG(q.cost_pct_200), 2) AS avg_cost_200,
       ROUND(100.0 * AVG(q.cost_pct_200 <= 3), 1) AS pct_at_or_below_3
FROM quotes q
JOIN periods p ON p.period_id = q.period_id
WHERE q.transparent = 'yes'
GROUP BY p.year
ORDER BY p.year;

-- Q4. Average cost by provider type, 2024 onward
SELECT q.provider_type, COUNT(*) AS quotes,
       ROUND(AVG(q.cost_pct_200), 2) AS avg_cost_200
FROM quotes q
JOIN periods p ON p.period_id = q.period_id
WHERE q.transparent = 'yes' AND p.year >= 2024
GROUP BY q.provider_type
ORDER BY avg_cost_200;

-- Q5. Italy, 2024 onward, with and without Banca Intesa SanPaolo's own service
SELECT ROUND(AVG(q.cost_pct_200), 2) AS with_bank,
       ROUND(AVG(CASE WHEN pr.provider <> 'Banca Intesa SanPaolo' THEN q.cost_pct_200 END), 2) AS without_bank
FROM quotes q
JOIN countries c  ON c.country_id   = q.country_id
JOIN providers pr ON pr.provider_id = q.provider_id
JOIN periods p    ON p.period_id    = q.period_id
WHERE q.transparent = 'yes' AND p.year >= 2024 AND c.country = 'Italy';

-- Q6. Cheapest quote in each country in the latest quarter (window function)
WITH ranked AS (
  SELECT c.country, pr.provider, q.cost_pct_200,
         ROW_NUMBER() OVER (PARTITION BY c.country ORDER BY q.cost_pct_200) AS place
  FROM quotes q
  JOIN countries c  ON c.country_id   = q.country_id
  JOIN providers pr ON pr.provider_id = q.provider_id
  WHERE q.transparent = 'yes' AND q.period_id = (SELECT MAX(period_id) FROM periods))
SELECT country, provider, cost_pct_200
FROM ranked WHERE place = 1
ORDER BY cost_pct_200;
