# Tableau part

Use `tableau_data.csv`. It is already cleaned: 3,889 World Bank price quotes for sending money to Egypt.

## Rules, so our numbers match
- One row is a **price quote**, not a transfer. Don't call anything volume, senders or transactions.
- Always filter `transparent` = yes.
- Use **Average** or **Median** of `cost_pct_200`, never Sum.
- `cost_pct_200` = total cost in % when sending $200. A value of 4.5 means 4.5%, so don't format it as a Tableau percentage.
- Use `quarter_start` as the date. 2025 Q2 is missing from the World Bank source.

## Sheets to make
1. **Trend:** `year` against average and median `cost_pct_200`, as two lines.
2. **Cost by country:** bars, `year` 2024 and later, sorted.
3. **Cheapest providers:** bars, `year` 2024 and later, only providers with 10 or more quotes.
4. **Map:** `country` coloured by average `cost_pct_200`.
5. **$200 against $500:** average of both costs by country.

Put them on one dashboard with filters for `year` and `country`.

## Check your numbers (transparent = yes, 2024 and later)
Average `cost_pct_200`:

- Jordan: 2.37%
- Kuwait: 2.80%
- United Arab Emirates: 3.55%
- Bahrain: 4.29%
- Saudi Arabia: 5.13%
- United States: 5.44%
- Qatar: 6.32%
- Italy: 9.55%

## Save and cite
- Save as a **packaged workbook (.twbx)** so the data is inside it, and put it in this folder.
- Source line on the dashboard: The World Bank, Remittance Prices Worldwide, available at http://remittanceprices.worldbank.org
