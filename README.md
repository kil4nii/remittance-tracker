# Remittance Tracker: the cost of sending money to Egypt

Final project for DDSC507 Data Wrangling and Visualization, ESLSCA University, Fall 2026.

**Team:** Mohamed Kilany, Marwan Maghrabi, Amr Sidky, Mazen Abdelrasoul

We use real World Bank price data to find out how much it costs to send money to Egypt, which countries and providers are cheapest, and how the cost has changed since 2016.

Each row is a **price quote** collected by the World Bank, not an actual transfer. Total cost is the fee plus the exchange rate margin, as a percentage of the amount sent.

## Files

| File | What it is |
|---|---|
| `Remittance_Tracker.ipynb` | Main notebook: cleaning, SQL database, analysis and charts |
| `worldbank_egypt_remittance_prices.csv` | Raw data, 3,891 rows |
| `prep.py` | Builds the database without opening the notebook |
| `remittance_prices.db` | SQLite database, 5 related tables |
| `sql/` | Table definitions and analysis queries |
| `dashboard.py` | Interactive Streamlit dashboard |
| `tableau/` | Clean data for the Tableau workbook |
| `Remittance Tracker Technical Report.docx` | Full report |
| `Remittance Tracker Presentation.pptx` | Slides |

## Run it

Needs Python 3.10 or later, for example Anaconda.

    pip install -r requirements.txt

1. Open `Remittance_Tracker.ipynb` in VS Code and choose **Run All**.
2. Start the dashboard: `python -m streamlit run dashboard.py`

## Data source

The World Bank, Remittance Prices Worldwide, available at http://remittanceprices.worldbank.org (CC BY 4.0).

The CSV comes from a cleaned copy at https://github.com/sendyhadi/remittance_cost. We checked its Egypt rows against the official World Bank workbook, and providers and $200 total costs match on all 3,891 rows. The World Bank does not endorse this project.
