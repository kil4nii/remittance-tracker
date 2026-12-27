"""Remittance Tracker: the cost of sending money to Egypt.
Run with:  streamlit run dashboard.py   (or: python -m streamlit run dashboard.py)"""
import inspect
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DB = Path(__file__).resolve().parent / "remittance_prices.db"
BLUE, ORANGE, GREY = "#2a78d6", "#eb6834", "#b9c0c8"
GRID = "rgba(128,128,128,0.2)"
UN_TARGET = 3      # UN goal: sending money should cost 3% or less
MIN_QUOTES = 10    # a provider needs this many quotes to be ranked
ALL = "All countries"

st.set_page_config(page_title="Remittance Tracker", layout="wide")

# Newer Streamlit versions use width="stretch", older ones use_container_width.
if "width" in inspect.signature(st.plotly_chart).parameters:
    FULL_WIDTH = {"width": "stretch"}
else:
    FULL_WIDTH = {"use_container_width": True}


# ---- Helpers ----
def query(sql, params=()):
    """Run a SQL query on the database (opened read-only) and return a table."""
    con = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)
    try:
        return pd.read_sql_query(sql, con, params=params)
    finally:
        con.close()


def show(fig, height, **layout):
    fig.update_layout(height=height, margin=dict(l=10, r=30, t=10, b=10), showlegend=False,
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", **layout)
    st.plotly_chart(fig, config={"displayModeBar": False}, **FULL_WIDTH)


def cost_bars(names, data, height, colors=BLUE):
    """Horizontal bars of average cost, cheapest at the top."""
    fig = go.Figure(go.Bar(
        x=data.avg_cost, y=names, orientation="h", marker_color=colors, customdata=data.quotes,
        text=data.avg_cost.map("{:.2f}%".format), textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>Average cost: %{x:.2f}%<br>Quotes: %{customdata:,}<extra></extra>"))
    low, high = min(0, data.avg_cost.min() * 1.3), max(data.avg_cost.max() * 1.2, 0.5)
    show(fig, height, bargap=.35, xaxis=dict(visible=False, range=[low, high]),
         yaxis=dict(autorange="reversed", automargin=True, title=None))


# ---- Page title and database check ----
st.title("Remittance Tracker: the cost of sending money to Egypt")
st.caption("Price quotes collected by World Bank researchers. Cost = transfer fee + exchange rate margin, "
           "as a % of the amount sent.")
try:
    if not DB.is_file():
        raise FileNotFoundError(DB)
    years = query("SELECT MIN(p.year) first, MAX(p.year) last "
                  "FROM quotes q JOIN periods p ON p.period_id = q.period_id").iloc[0]
    countries = query("SELECT country FROM countries ORDER BY country")["country"].tolist()
    if pd.isna(years["first"]):
        raise ValueError("no quotes")
except (FileNotFoundError, ValueError, sqlite3.Error, pd.errors.DatabaseError):
    st.error("The database remittance_prices.db is missing or incomplete. Run the notebook "
             "**Remittance_Tracker.ipynb** first: it creates the database in the same folder as "
             "dashboard.py. Then refresh this page.")
    st.stop()

# ---- Filters ----
a, b, c = st.columns([2, 1, 1])
first, last = int(years["first"]), int(years["last"])
if first < last:
    start, end = a.slider("Years", first, last, (first, last))
else:
    start = end = first
country = b.selectbox("Sending country", [ALL] + countries)
amount = c.selectbox("Amount sent", [200, 500], format_func="${}".format)

# Every query below starts from this filtered table. The ? marks are filled in by PARAMS.
SELECTED = """
WITH selected AS (
    SELECT p.year, p.quarter, c.country, pr.provider, q.provider_type, m.payment_method, q.speed,
           CASE WHEN ? = 200 THEN q.cost_pct_200 ELSE q.cost_pct_500 END AS cost
    FROM quotes q
    JOIN periods p          ON p.period_id = q.period_id
    JOIN countries c        ON c.country_id = q.country_id
    JOIN providers pr       ON pr.provider_id = q.provider_id
    JOIN payment_methods m  ON m.payment_method_id = q.payment_method_id
    WHERE q.transparent = 'yes'
      AND p.year BETWEEN ? AND ?
      AND (? = 'All countries' OR c.country = ?)
)
"""
PARAMS = (amount, start, end, country, country)

# ---- Headline numbers ----
# SQLite has no median function: sort the costs and average the middle one or two.
k = query(SELECTED + """, ranked AS (
    SELECT cost, ROW_NUMBER() OVER (ORDER BY cost) AS pos, COUNT(*) OVER () AS n FROM selected)
SELECT COUNT(*) AS quotes, AVG(cost) AS average, 100.0 * AVG(cost <= ?) AS share,
       AVG(CASE WHEN pos IN ((n + 1) / 2, (n + 2) / 2) THEN cost END) AS median
FROM ranked""", PARAMS + (UN_TARGET,)).iloc[0]
if k["quotes"] == 0:
    st.info("No price quotes match these filters. Try a wider range of years or choose "
            f"\"{ALL}\".")
    st.stop()
for col, (label, value) in zip(st.columns(4), [
        ("Average cost", f"{k['average']:.2f}%"), ("Median cost", f"{k['median']:.2f}%"),
        ("Price quotes", f"{int(k['quotes']):,}"),
        (f"Quotes at or below the UN {UN_TARGET}% target", f"{k['share']:.1f}%")]):
    col.metric(label, value)

# ---- Yearly trend ----
st.subheader(f"Cost of sending ${amount} by year")
d = query(SELECTED + """, ranked AS (
    SELECT year, cost, ROW_NUMBER() OVER (PARTITION BY year ORDER BY cost) AS pos,
           COUNT(*) OVER (PARTITION BY year) AS n FROM selected)
SELECT year, COUNT(*) AS quotes, AVG(cost) AS average,
       AVG(CASE WHEN pos IN ((n + 1) / 2, (n + 2) / 2) THEN cost END) AS median
FROM ranked GROUP BY year ORDER BY year""", PARAMS)
fig = go.Figure()
end_point = d.iloc[-1]
top = max(d.average.max(), d["median"].max(), UN_TARGET)
labels_close = abs(end_point["average"] - end_point["median"]) < 0.08 * top  # move labels apart if they would touch
for column, name, color in (("average", "Average", BLUE), ("median", "Median", ORANGE)):
    fig.add_scatter(x=d.year, y=d[column], name=name, mode="lines+markers", customdata=d.quotes,
                    line=dict(color=color, width=2), marker=dict(size=8),
                    hovertemplate=name + " %{x}: %{y:.2f}%<br>Quotes: %{customdata:,}<extra></extra>")
    other = end_point["median" if column == "average" else "average"]
    above = end_point[column] > other or (end_point[column] == other and column == "average")
    fig.add_annotation(x=end_point.year, y=end_point[column], text=f"<b>{name} {end_point[column]:.2f}%</b>",
                       showarrow=False, xanchor="left", xshift=10, yshift=(8 if above else -8) if labels_close else 0,
                       font=dict(color=color, size=14))
fig.add_hline(y=UN_TARGET, line=dict(color="#8a9099", width=1, dash="dash"))
fig.add_annotation(x=0, xref="paper", y=UN_TARGET, text=f"UN target {UN_TARGET}%", showarrow=False,
                   xanchor="left", yshift=-10, font=dict(color="#737a83", size=13))
show(fig, 340, xaxis=dict(tickvals=d.year.tolist(), tickformat="d", range=[start - .4, end + 1.2], showgrid=False, title=None),
     yaxis=dict(ticksuffix="%", rangemode="tozero", gridcolor=GRID, title=None))
notes = []
if start <= 2016 <= end:
    notes.append("2016 starts in Q2")
if start <= 2025 <= end:
    notes.append("2025 covers Q1 and Q3 only (the source has no Q2)")
if notes:
    st.caption("; ".join(notes) + ".")

left, right = st.columns(2)
# ---- Average cost by country ----
with left:
    st.subheader("Average cost by sending country")
    d = query(SELECTED + "SELECT country, AVG(cost) AS avg_cost, COUNT(*) AS quotes "
              "FROM selected GROUP BY country ORDER BY avg_cost", (amount, start, end, ALL, ALL))
    cost_bars(d.country, d, 400, [BLUE if country in (ALL, name) else GREY for name in d.country])
    if country != ALL:
        st.caption(f"All countries stay visible for comparison; {country} is in blue.")
# ---- Cheapest providers ----
with right:
    st.subheader("Cheapest providers")
    d = query(SELECTED + "SELECT provider, AVG(cost) AS avg_cost, COUNT(*) AS quotes FROM selected "
              "GROUP BY provider HAVING COUNT(*) >= ? ORDER BY avg_cost, provider LIMIT 10", PARAMS + (MIN_QUOTES,))
    if d.empty:
        st.info(f"No provider has at least {MIN_QUOTES} quotes for these filters. Try a wider range of years.")
    else:
        cost_bars(d.provider, d, max(130, 40 * len(d)))
    st.caption(f"Up to 10 lowest averages. Only providers with at least {MIN_QUOTES} quotes in the selection "
               "are ranked. A provider may serve only one sending country.")

# ---- Average cost by provider type ----
st.subheader("Average cost by provider type")
d = query(SELECTED + "SELECT provider_type, AVG(cost) AS avg_cost, COUNT(*) AS quotes "
          "FROM selected GROUP BY provider_type ORDER BY avg_cost", PARAMS)
names = d.provider_type + d.quotes.map(lambda n: f" ({n:,} quote{'' if n == 1 else 's'})")
cost_bars(names, d, 50 * len(d) + 40)
st.caption("Averages based on only a few quotes are less reliable.")

# ---- Data browser ----
with st.expander("Browse the price quotes"):
    d = query(SELECTED + 'SELECT quarter AS "Quarter", country AS "Sending country", provider AS "Provider", '
              'provider_type AS "Provider type", payment_method AS "Payment method", speed AS "Speed", '
              'cost AS "Cost (%)" FROM selected ORDER BY quarter DESC, country, provider LIMIT 500', PARAMS)
    st.dataframe(d, hide_index=True, column_config={"Cost (%)": st.column_config.NumberColumn(format="%.2f")})
    st.caption(f"Showing {len(d):,} of {int(k['quotes']):,} matching quotes, newest first (500 at most).")

st.caption("Every quote counts equally; results are not weighted by how much money people send. Only quotes the "
           "World Bank marks as transparent are used. A cost can be slightly below 0% when the "
           "provider's exchange rate beat the reference rate.")
st.caption("Source: The World Bank, Remittance Prices Worldwide, available at "
           "http://remittanceprices.worldbank.org (CC BY 4.0).")
