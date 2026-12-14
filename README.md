# FDIC Bank Performance & Peer Benchmarking

An independent Power BI portfolio project exploring U.S. bank financial performance, balance-sheet trends, and peer differences using public FDIC data.

> **Status:** Data extraction, QA, star-schema definitions, DAX measures, and the four-page report layout are complete. Power BI Desktop development and final native PBIX validation are complete enough for portfolio review, but the native PBIX/Screenshot exports should be refreshed after the final Desktop cache and pending query changes are applied. This project is independent of the Olist E-commerce Analytics project.

## Business problem

How do the financial performance and balance-sheet indicators of FDIC-insured institutions change over time, and how do they differ across institution types and states? The analysis is descriptive: it can identify patterns for further review, but cannot establish their causes.

## Data

The project uses the FDIC BankFind Suite API:

- [Financial information](https://api.fdic.gov/banks/financials): quarterly records keyed by certificate and report date.
- [Institution information](https://api.fdic.gov/banks/institutions): reference attributes such as name, state, institution class, and active status.
- [API documentation and field definitions](https://api.fdic.gov/banks/docs).

The initial extraction window is 2015-01-01 through 2026-12-31. The actual last report date is determined by the FDIC source; an extraction manifest records its index and timestamp. The project keeps every returned financial record in the selected window, including inactive institutions, to avoid restricting history to current survivors.

The validated local snapshot contains 244,615 institution-quarter records across 47 report dates, from 2015-Q1 through 2026-Q3. Its latest-quarter asset and deposit totals reconcile to the FDIC API aggregate response.

## Technical architecture

```text
FDIC BankFind API
    |
    +-- timestamped, unmodified JSON pages --> data/raw/
    |
    +-- normalized staging CSVs ------------> data/processed/
                                                  |
                                             Power Query
                                                  |
                       DimDate --- FactBankQuarterly --- DimInstitution
                                                  |
                                                DAX
                                                  |
                                          Native Power BI report
```

The Python extractor uses only the standard library to page the API, retain raw response snapshots, normalize the API envelope into CSV staging tables, and fail on duplicate model keys. It retains financial-history certificates missing from the current reference endpoint as explicit unmatched dimension records with blank attributes. Power Query is responsible for report-ready types, names, date fields, and source-semantic transformations. No database or SQL layer is needed for this scope.

### Model grain and relationships

- `FactBankQuarterly`: one row per `CERT × REPDTE`; monetary fields retain FDIC source units.
- `DimInstitution`: one row per `CERT`, using the latest reference attributes available from the source extract. Historical results grouped by state or class therefore use current reference attributes, not a historically reconstructed institution profile.
- `DimDate`: a contiguous calendar table related one-to-many to the fact on report date.
- Relationships filter from dimensions to fact. No branch-level data is combined with this quarterly institution-level fact.

See [data model notes](docs/data_model.md), [field notes](docs/data_dictionary.md), [measure methodology](docs/dax_measures.md), [dashboard design](docs/dashboard_design.md), and [validated findings](docs/findings.md).

## Reproduce the data preparation

Requirements: Python 3.10+ and an internet connection. No third-party Python packages are required.

From the project directory:

```powershell
python scripts\prepare_data.py
```

Optional date overrides:

```powershell
python scripts\prepare_data.py --start-date 2015-01-01 --end-date 2026-12-31
```

The script writes timestamped source responses under `data/raw/` and staging CSVs plus an extraction manifest under `data/processed/`. These data files are excluded from Git to keep the repository lightweight; rerun the script to recreate them.

## Power BI report

The report contains Executive Overview, Bank/Peer Performance, Trends & Risk Signals, and Institution Profile pages. M-query source files, DAX measures, the report definition, and the semantic-model TMDL files are in `powerbi/`.

Open `powerbi/fdic_bank_performance.pbip` in Power BI Desktop. The report uses a `pDataFolder` text parameter that points to this project's `data\processed` folder. The processed CSVs are Git-ignored, so rerun `scripts\prepare_data.py` before the first local Desktop refresh if they are not present.

The model includes:

- `FactBankQuarterly`: quarterly institution-level balances and reported performance ratios.
- `DimInstitution`: institution reference attributes, current as of the source extract.
- `DimDate`: a generated date table marked for time intelligence.
- `_Measures`: DAX measures organized into Portfolio, Trend, Benchmark, and Dynamic display folders.

After opening the PBIP, apply pending query changes and refresh the model. [Install or update Power BI Desktop](https://apps.microsoft.com/detail/9NTXR16HNW1T?hl=en-US&gl=US).

## Validation and report status

- Five Python unit tests pass.
- The staged data QA status is `passed`.
- The fact table contains 244,615 institution-quarter rows across 47 reporting dates.
- The latest available report date is 2026-09-30.
- Source fields and calculated fact keys are validated before Power BI import.
- Latest financial values are reported in FDIC source units; dollar-denominated measures convert source thousands to billions or millions consistently.

The PBIP format preserves the report and semantic-model definitions for source review and version control. Native `.pbix` export and screenshots should be produced after applying the final Desktop changes and visually validating all four pages.

## Limitations

- FDIC data describes U.S. FDIC-insured institutions, not the full global banking sector.
- Source fields and reporting practices may change over time; mergers and certificate changes can affect longitudinal comparisons.
- The institution dimension is a current reference snapshot, so its state/class attributes are not historical attributes.
- Institution-level reported ratios are not portfolio ratios. A simple mean is an equally weighted bank comparison, not a consolidated industry return.
- Patterns and associations are not evidence of causation.

## Repository layout

```text
data/
  raw/                 # Local, timestamped API response snapshots (Git-ignored)
  processed/           # Local staging CSVs and manifest (Git-ignored)
scripts/
  prepare_data.py      # Reproducible extraction, normalization, and key checks
powerbi/
  queries/             # Reviewable Power Query M sources
docs/                  # Model, fields, DAX methodology, and validated findings
screenshots/           # Report captures, added after report validation
```
