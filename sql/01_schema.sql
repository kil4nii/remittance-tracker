-- Remittance Tracker database (SQLite). WARNING: running this empties the tables.
-- The notebook runs the same statements and then loads the cleaned data.

DROP TABLE IF EXISTS quotes;
DROP TABLE IF EXISTS countries;
DROP TABLE IF EXISTS providers;
DROP TABLE IF EXISTS periods;
DROP TABLE IF EXISTS payment_methods;

CREATE TABLE countries (country_id INTEGER PRIMARY KEY, country TEXT NOT NULL UNIQUE, iso3 TEXT NOT NULL UNIQUE, region TEXT NOT NULL);

CREATE TABLE providers (provider_id INTEGER PRIMARY KEY, provider TEXT NOT NULL UNIQUE);

CREATE TABLE periods (period_id INTEGER PRIMARY KEY, year INTEGER NOT NULL, quarter_no INTEGER NOT NULL CHECK (quarter_no BETWEEN 1 AND 4), quarter TEXT NOT NULL UNIQUE);

CREATE TABLE payment_methods (payment_method_id INTEGER PRIMARY KEY, payment_method TEXT NOT NULL UNIQUE);

CREATE TABLE quotes (quote_id INTEGER PRIMARY KEY,
  country_id INTEGER NOT NULL REFERENCES countries(country_id), provider_id INTEGER NOT NULL REFERENCES providers(provider_id),
  period_id INTEGER NOT NULL REFERENCES periods(period_id), payment_method_id INTEGER NOT NULL REFERENCES payment_methods(payment_method_id),
  provider_type TEXT NOT NULL, access_point TEXT, pickup_method TEXT, speed TEXT, transparent TEXT NOT NULL CHECK (transparent IN ('yes','no')),
  cost_pct_200 REAL NOT NULL, cost_pct_500 REAL NOT NULL, cost_usd_200 REAL NOT NULL);
