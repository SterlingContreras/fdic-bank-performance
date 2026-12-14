# DAX measure methodology

The following measures are implemented in the semantic model inside a dedicated `_Measures` table and organized into `Portfolio`, `Trend`, `Benchmark`, and `Dynamic` display folders. Measure definitions are maintained in [`powerbi/measures.dax`](../powerbi/measures.dax).

| Measure | Folder | Purpose and calculation |
|---|---|---|
| `Assets at selected report date ($B)` | Portfolio | Sum assets at the latest available report date in the current date selection, converted from FDIC $thousands to US$ billions. Institution filters are retained for the sum; the selected date is based on the full comparison set. Assets are semi-additive across time. |
| `Deposits at selected report date ($B)` | Portfolio | Same point-in-time logic as assets. |
| `Institutions at selected report date` | Portfolio | `DISTINCTCOUNT` of certificates at the latest available report date in the current selection. |
| `Net income (quarter, $M)` | Portfolio | Sum quarter flow derived from year-to-date source values in Power Query and convert to US$ millions; incomplete prior-quarter comparisons remain blank. |
| `Net income at selected report date ($M)` | Portfolio | Point-in-time quarter net income ($M) evaluated at the latest report date in the current selection, matching balance-sheet KPI card alignment. |
| `Deposit-to-asset ratio %` | Portfolio | Ratio of selected-date deposits to selected-date assets (`DIVIDE`), providing a descriptive balance-sheet funding-mix indicator. |
| `Assets at prior-year report date` | Trend | Prior-year comparison balance via `DATEADD ( DimDate[Date], -1, YEAR )`. |
| `Assets year-over-year change %` | Trend | Nominal year-over-year percentage change in total assets (`DIVIDE`). |
| `Deposits at prior-year report date` | Trend | Prior-year comparison deposits via `DATEADD ( DimDate[Date], -1, YEAR )`. |
| `Deposits year-over-year change %` | Trend | Nominal year-over-year percentage change in total deposits (`DIVIDE`). |
| `Mean reported ROA at selected report date` | Benchmark | Equally weighted mean of institution-reported ROA at the selected date (`AVERAGEX` over `VALUES ( DimInstitution[BankCertificate] )`). This is not a consolidated portfolio return. |
| `Median reported ROA at selected report date` | Benchmark | Median institution-level ROA for the selected date (`MEDIANX`); the primary typical-bank profitability summary because the source contains extreme outliers. |
| `Median reported NIMY at selected report date` | Benchmark | Median institution-level annual net-interest-margin ratio (`NIMY`) for the selected report date. |
| `Asset rank` | Benchmark | Dense rank (`RANKX`) of institutions by selected-period assets within `ALLSELECTED ( DimInstitution )`, guarded to evaluate only at institution scope (blank on grand totals). |
| `Share of selected-period assets` | Benchmark | Institution or peer asset value divided by all-institution assets (`ALL ( DimInstitution )`) at the selected report date. |
| `Top 10 asset share` | Benchmark | `TOPN` and `SUMX` comparing the largest ten institutions in `ALLSELECTED ( DimInstitution )` with total assets in that same comparison set. |
| `Institutions with negative ROA` | Benchmark | `COUNTROWS ( FILTER ( ... ) )` counting reporting institutions with negative source-reported ROA (`BankROA < 0`, non-blank) at the selected date. |
| `% of institutions with negative ROA` | Benchmark | Share of reporting institutions at the selected date with negative reported ROA (`DIVIDE`). |
| `Selected peer metric` | Dynamic | `SWITCH` measure controlled by the disconnected `MetricSelector` table, dynamically switching peer charts between Assets ($B), Deposits ($B), Median ROA (%), and Median NIMY (%). |
| `Selected peer metric (Top 12 States)` | Dynamic | `RANKX`-filtered view of `Selected peer metric` restricting state comparison bars to the top 12 states in `ALLSELECTED` context. |
| `Selected report date label` | Dynamic | Dynamic text label showing the active snapshot date (`"Snapshot Date: yyyy-mm-dd"`). |

## Modeling and formatting rules

- Do not treat a sum or total of reported ratios (`ROA`, `ROE`, `NIMY`, `NIMYQ`) as a portfolio KPI.
- Preserve FDIC ratio values as percentage points; display them with literal-percent formatting (`0.00"%"`) rather than Power BI's built-in percentage format (which multiplies by 100).
- Use `CALCULATE`, `FILTER`, `ALL`/`REMOVEFILTERS`, `DISTINCTCOUNT`, `SUMX`/`AVERAGEX`/`MEDIANX`, `RANKX`, `DATEADD`, context transition, variables, and `SWITCH` only where they serve documented analytical purposes.
