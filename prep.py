"""Builds remittance_prices.db from the raw CSV, using the same cleaning rules as Remittance_Tracker.ipynb.
Run: python prep.py"""
import pandas as pd, sqlite3
raw = pd.read_csv("worldbank_egypt_remittance_prices.csv")
df = raw.rename(columns={"Quarter":"quarter","Sender ISO3":"iso3","Sender":"country","Provider":"provider","Provider type":"provider_type",
  "Payment instrument":"payment_method","Access point":"access_point","Pickup method":"pickup_method","Speed":"speed","Transparent":"transparent",
  "Total cost % (USD 200)":"cost_pct_200","Total cost % (USD 500)":"cost_pct_500"})
df = df[["quarter","iso3","country","provider","provider_type","payment_method","access_point","pickup_method","speed","transparent","cost_pct_200","cost_pct_500"]].copy()
text = df.select_dtypes(exclude="number").columns
df[text] = df[text].apply(lambda s: s.str.strip())
df["provider"] = df["provider"].replace({"Transferwise":"Wise"})
df["provider_type"] = df["provider_type"].str.replace("Post office","Post Office")
df["payment_method"] = df["payment_method"].str.replace("Credit Card","Credit card").str.replace(",",", ")
df["pickup_method"] = df["pickup_method"].replace({"Bank account (own/partner bank)":"Bank account"})
print("exact duplicates after cleaning:", df.duplicated().sum())
df = df.drop_duplicates().reset_index(drop=True)
df["year"] = df["quarter"].str[:4].astype(int); df["quarter_no"] = df["quarter"].str[5].astype(int)
df["quarter"] = df["year"].astype(str) + " Q" + df["quarter_no"].astype(str)
df["region"] = df["country"].map({"Saudi Arabia":"Gulf","United Arab Emirates":"Gulf","Kuwait":"Gulf","Qatar":"Gulf","Bahrain":"Gulf","Jordan":"Levant","Italy":"Europe","United States":"North America"})
df["cost_usd_200"] = (df["cost_pct_200"] * 2).round(2)
def dim(cols, idname):
    d = df[cols].drop_duplicates().sort_values(cols).reset_index(drop=True); d.insert(0, idname, d.index + 1); return d
countries = dim(["country","iso3","region"],"country_id"); providers = dim(["provider"],"provider_id")
periods = dim(["year","quarter_no","quarter"],"period_id"); payment_methods = dim(["payment_method"],"payment_method_id")
q = df.merge(countries).merge(providers).merge(periods).merge(payment_methods)
q = q[["country_id","provider_id","period_id","payment_method_id","provider_type","access_point","pickup_method","speed","transparent","cost_pct_200","cost_pct_500","cost_usd_200"]]
q = q.sort_values(["period_id","country_id","provider_id"]).reset_index(drop=True); q.insert(0,"quote_id",q.index+1)
con = sqlite3.connect("remittance_prices.db")
con.executescript("""
DROP VIEW IF EXISTS quote_details; DROP TABLE IF EXISTS quotes; DROP TABLE IF EXISTS countries; DROP TABLE IF EXISTS providers; DROP TABLE IF EXISTS periods; DROP TABLE IF EXISTS payment_methods;
CREATE TABLE countries (country_id INTEGER PRIMARY KEY, country TEXT NOT NULL UNIQUE, iso3 TEXT NOT NULL UNIQUE, region TEXT NOT NULL);
CREATE TABLE providers (provider_id INTEGER PRIMARY KEY, provider TEXT NOT NULL UNIQUE);
CREATE TABLE periods (period_id INTEGER PRIMARY KEY, year INTEGER NOT NULL, quarter_no INTEGER NOT NULL CHECK (quarter_no BETWEEN 1 AND 4), quarter TEXT NOT NULL UNIQUE);
CREATE TABLE payment_methods (payment_method_id INTEGER PRIMARY KEY, payment_method TEXT NOT NULL UNIQUE);
CREATE TABLE quotes (quote_id INTEGER PRIMARY KEY,
  country_id INTEGER NOT NULL REFERENCES countries(country_id), provider_id INTEGER NOT NULL REFERENCES providers(provider_id),
  period_id INTEGER NOT NULL REFERENCES periods(period_id), payment_method_id INTEGER NOT NULL REFERENCES payment_methods(payment_method_id),
  provider_type TEXT NOT NULL, access_point TEXT, pickup_method TEXT, speed TEXT, transparent TEXT NOT NULL CHECK (transparent IN ('yes','no')),
  cost_pct_200 REAL NOT NULL, cost_pct_500 REAL NOT NULL, cost_usd_200 REAL NOT NULL);
""")
for n,d in dict(countries=countries,providers=providers,periods=periods,payment_methods=payment_methods,quotes=q).items(): d.to_sql(n,con,if_exists="append",index=False)
con.commit(); print({t:con.execute(f"select count(*) from {t}").fetchone()[0] for t in ["countries","providers","periods","payment_methods","quotes"]}, con.execute("pragma foreign_key_check").fetchall())
B="from quotes q join countries using(country_id) join providers using(provider_id) join periods using(period_id) where transparent='yes'"
for s in [f"select country,count(*) n,round(avg(cost_pct_200),2) c200,round(avg(cost_pct_500),2) c500 {B} and year>=2024 group by 1 order by 3",
 f"select provider,count(*) n,round(avg(cost_pct_200),2) c,count(distinct country) k {B} and year>=2024 group by 1 having n>=10 order by 3",
 f"select provider_type,count(*) n,round(avg(cost_pct_200),2) c {B} and year>=2024 group by 1 order by 3",
 f"select speed,count(*) n,round(avg(cost_pct_200),2) c {B} and year>=2024 group by 1 order by 3",
 f"select year,count(*),round(avg(cost_pct_200),2),round(100.0*avg(cost_pct_200<=3),1) under3 {B} group by 1",
 f"select count(*),round(avg(cost_pct_200),2),round(avg(cost_pct_500),2) {B}"]: print(pd.read_sql(s,con).to_string())
