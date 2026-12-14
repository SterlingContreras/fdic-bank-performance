# Findings and business implications

## Scope and method

The results below use FDIC BankFind financials for report dates 2015-03-31 through 2026-09-30 (47 quarters). The extraction returned 244,615 institution-quarter records. The latest quarter's independently calculated asset and deposit totals match the FDIC API aggregation for 2026-09-30.

Balances are reported in thousands of U.S. dollars and converted here to US$ billions/trillions for readability. Growth comparisons are nominal and are not inflation-adjusted. Quarter income is derived from the source year-to-date `NETINC` values, using a prior-quarter difference only when both values are present.

## 1. Fewer institutions report in the latest quarter

- The count fell from 6,496 in 2015-Q1 to 4,284 in 2026-Q3: 2,212 fewer, or **34.1%**.
- The count is the number of certificates with a report in each quarter; it is not a count of active branches or a count of mergers.

**Why it matters:** Peer coverage and the number of independent institutions represented in the data changed substantially over the period.

**Practical implication:** Use institution counts as a trend and comparison-set KPI. To explain the change or assess local access, enrich the analysis with FDIC structure-change, failure, branch, or deposit data. The current financial series alone does not establish why institutions left or entered the reporting population.

## 2. Nominal balances grew, with deposits outpacing assets

- Aggregate assets rose from **US$15.98T** in 2015-Q1 to **US$26.95T** in 2026-Q3 (**+68.7% nominal**).
- Aggregate deposits rose from **US$12.06T** to **US$21.06T** (**+74.6% nominal**).
- Deposits therefore grew faster than assets over this window, but these totals do not identify the funding or balance-sheet causes.

**Why it matters:** Deposit and asset trends should be read together; absolute growth alone does not describe profitability, liquidity, or risk.

**Practical implication:** Track deposit-to-asset mix and compare growth by peer group and geography. Before making real-growth claims, adjust monetary trends for inflation and review the underlying institution composition.

## 3. Deposit balances were especially volatile around 2020–2023

- At 2020-Q4, assets were **17.2%** higher and deposits **22.5%** higher than 2019-Q4.
- At 2023-Q1, deposits were **5.9% lower** year over year while assets were **1.0% lower**.
- By 2026-Q3, year-over-year growth was **6.2%** for assets and **5.9%** for deposits.

**Why it matters:** Aggregate deposits moved more sharply than aggregate assets in these periods.

**Practical implication:** Treat deposit growth and contraction as a monitoring signal; evaluate funding stability and liquidity using institution-level context before making operational decisions. This descriptive time-series pattern does not establish a cause or imply that all banks followed it.

## 4. Asset concentration remained high, with a modest increase

- The ten largest institutions represented **52.7%** of reported assets in 2015-Q1 and **53.8%** in 2026-Q3, a **1.1 percentage-point increase**.
- The share stayed close to half of aggregate assets across the period; the series is more consistent with persistently high concentration than a sudden step-change.

**Why it matters:** System-level totals can obscure the difference between the largest banks and the much larger number of smaller institutions.

**Practical implication:** Use the top-ten share as a descriptive concentration KPI alongside peer-level trends. Do not infer competitive harm, systemic risk, or causation from this share alone.

## Data-quality notes

- 84 certificates in the financial history were absent from the current institution-reference response. They remain in the model as explicit `Financial history only` dimension rows with blank descriptive attributes; no financial facts were dropped.
- 799 records have blank values for several income-statement fields, including `NETINC` and `EINTEXP`. Blanks are preserved, not converted to zero; quarterly flow calculations require a valid current and preceding YTD value.
- Reported ratios contain extreme values (for example, maximum source `ROA` 562.3 percentage points and `NIMY` 1,125). No values were clipped. Use medians and inspect distributions rather than relying on a mean or treating the extremes as representative.
- These are descriptive findings from reported data; correlation and timing do not establish causation.
