# FDIC Bank Performance & Peer Benchmarking

## Live Interactive Dashboard

The Power BI report is a desktop BI project and is not currently deployed to a public web service.

Open `powerbi/fdic_bank_performance.pbip` in Microsoft Power BI Desktop to explore the report locally.

An end-to-end business intelligence project analyzing the financial performance of FDIC-insured U.S. institutions using public FDIC BankFind data and Microsoft Power BI. The project examines asset and deposit trends, institution growth, peer profitability, asset concentration, institution type, geographic differences, and risk signals across 47 quarterly reporting periods.

## Project Overview

This project transforms raw FDIC BankFind API responses into normalized staging data, a star-schema semantic model, DAX measures, and an interactive four-page Power BI report.

The workflow includes:

- Data extraction and validation using Python from the FDIC BankFind API.
- Raw response retention and reproducible staging CSV generation.
- Power Query transformations and report-ready data types.
- Star-schema modeling using a fact table and institution/date dimensions.
- DAX measures for KPIs, time intelligence, ranking, peer comparisons, and concentration analysis.
- Interactive Power BI reporting with slicers, cross-filtering, drill-through-ready layouts, and descriptive findings.

## Technology Stack

| Technology | Purpose |
|---|---|
| Microsoft Power BI Desktop | Data modeling and interactive reporting |
| Power Query / M | Data preparation and transformation |
| DAX | Measures, ranking, filtering, and time intelligence |
| TMDL | Version-controlled semantic-model definitions |
| Python | API extraction, normalization, and validation |
| FDIC BankFind API | Public banking financial and institution data |
| Git / GitHub | Version control and portfolio publication |

## Project Structure

```text
fdic-bank-performance/
├── data/
│   ├── raw/
│   └── processed/
├── docs/
│   ├── dashboard_design.md
│   ├── data_dictionary.md
│   ├── data_model.md
│   ├── dax_measures.md
│   └── findings.md
├── powerbi/
│   ├── fdic_bank_performance.Report/
│   ├── fdic_bank_performance.SemanticModel/
│   ├── fdic_bank_performance.pbip
│   ├── measures.dax
│   ├── queries/
│   └── theme.json
├── screenshots/
├── scripts/
│   ├── analyze_data.py
│   ├── prepare_data.py
│   └── validate_data.py
├── tests/
├── .gitignore
└── README.md
```

## Data Preparation

The extracted snapshot contains approximately 244,615 institution-quarter records across 47 reporting dates.

Data preparation included:

- Retrieving FDIC financial and institution records through the BankFind API.
- Preserving timestamped raw API responses.
- Enforcing unique `CERT × REPDTE` fact keys.
- Maintaining all financial-history certificates represented in the extract.
- Parsing report dates and validating quarter-end dates.
- Correcting and validating numeric data types.
- Adding explicit rows for financial-history certificates missing from the current institution reference data.
- Deriving quarterly net income from FDIC year-to-date values.
- Preserving missing values as blanks rather than converting them to zero.

The final fact grain is one row per bank certificate and report date.

Validation reports and source metadata are available under `data/processed/` after running the extraction scripts. The raw and processed datasets are intentionally excluded from Git.

## Database and Data Model Architecture

The project uses a Power BI star schema:

- `FactBankQuarterly`: one row per institution certificate and report date.
- `DimInstitution`: institution name, state, institution class, activity status, and reference attributes.
- `DimDate`: continuous date navigation with year and quarter fields.
- `_Measures`: centralized DAX measures organized into Portfolio, Trend, Benchmark, and Dynamic display folders.

Relationships use single-direction filtering from the dimension tables to `FactBankQuarterly`.

The institution dimension is a current reference snapshot rather than a historical, type-2 dimension. Older state and institution-class comparisons therefore use current reference attributes.

See [data model notes](docs/data_model.md), [field documentation](docs/data_dictionary.md), and [DAX methodology](docs/dax_measures.md).

## Key Analytical Findings

### Institution Coverage

The number of institutions reporting in each quarter declined from 6,496 in 2015-Q1 to 4,284 in 2026-Q3, a 34.1% decrease.

This is a reporting-population trend, not a measure of active branches or a direct count of mergers and closures.

### Balance-Sheet Growth

Aggregate nominal assets increased from approximately US$15.98 trillion in 2015-Q1 to US$26.95 trillion in 2026-09-30, a 68.7% increase.

Aggregate deposits increased from approximately US$12.06 trillion to US$21.06 trillion, a 74.6% increase.

These are nominal totals and have not been inflation-adjusted.

### Deposit Volatility

At 2020-Q4, assets were 17.2% higher and deposits 22.5% higher than in 2019-Q4.

By 2026-Q3, year-over-year growth was approximately 6.2% for assets and 5.9% for deposits.

The series highlights periods of aggregate deposit growth and contraction, but it does not identify the cause of those movements.

### Asset Concentration

The ten largest institutions represented approximately 52.7% of reported assets in 2015-Q1 and 53.8% in 2026-Q3.

The approximately 1.1 percentage-point increase indicates persistently high concentration rather than a sudden step-change. This measure is descriptive and should not be interpreted as evidence of competitive harm or systemic risk.

These findings describe observed patterns in the FDIC data and should not be interpreted as proof of causation.

## Interactive Dashboard

The Power BI report contains four pages:

1. **Executive Overview**
   - Total assets, deposits, institution count, median ROA, and top-ten concentration.
   - Balance-sheet trends and institution-class comparisons.
2. **Bank & Peer Performance**
   - State and institution-class peer comparisons.
   - Dynamic peer metrics and top-bank ranking.
3. **Trends & Risk Signals**
   - Net income, ROA, NIMY, negative-ROA institutions, and top-ten concentration over time.
4. **Institution Profile**
   - Institution-level balance-sheet history and performance ratios.

The report uses:

- Report-quarter, institution-class, state, and active-status slicers.
- Cross-filtering between report visuals.
- Drill-through-ready institution and peer layouts.
- Consistent chart colors and formatting from `powerbi/theme.json`.
- A snapshot-date measure to keep stock balances aligned to one reporting quarter.

Dashboard screenshots will be added to `screenshots/` after final Desktop cache refresh and visual validation.

## Reproducing the Project

### Requirements

- Microsoft Power BI Desktop
- Python 3.10 or later
- Internet access for the FDIC API
- Git

### 1. Clone the repository

```powershell
git clone https://github.com/SterlingContreras/fdic-bank-performance.git
cd fdic-bank-performance
```

### 2. Recreate the data

From the project root:

```powershell
python scripts\prepare_data.py
```

Optional date overrides:

```powershell
python scripts\prepare_data.py --start-date 2015-01-01 --end-date 2026-12-31
```

Validate the staging extract:

```powershell
python scripts\validate_data.py
python -m unittest discover -s tests -v
```

The scripts create timestamped raw responses and normalized CSV files under `data/`.

### 3. Open the Power BI report

Open:

```text
powerbi/fdic_bank_performance.pbip
```

Create or verify the Power Query text parameter `pDataFolder` so it points to the project's `data\processed` directory.

The semantic-model definitions already include the dimension relationships and DAX measures. Apply pending query changes and refresh the model if Power BI reports that the model cache is incomplete.

## Limitations

- The data covers U.S. FDIC-insured institutions, not the entire global banking sector.
- Institution attributes in `DimInstitution` are current reference values, not historically reconstructed attributes.
- FDIC reporting practices and source fields may change over time.
- Certificate changes, mergers, failures, and acquisitions can affect longitudinal comparisons.
- Institution ratios are not consolidated portfolio ratios.
- Simple cross-bank medians and means are equally weighted institution comparisons, not asset-weighted industry measures.
- The latest reporting period may contain reporting lag or future source updates.
- Descriptive trends and peer comparisons do not establish causation.

## Data Attribution

This project uses public data from the FDIC BankFind Suite:

- [FDIC financial information](https://api.fdic.gov/banks/financials)
- [FDIC institution information](https://api.fdic.gov/banks/institutions)
- [FDIC API documentation](https://api.fdic.gov/banks/docs)
