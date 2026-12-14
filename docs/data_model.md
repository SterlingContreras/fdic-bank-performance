# Data model

## Grain

`FactBankQuarterly` has exactly one row per FDIC certificate (`CERT`) and report date (`REPDTE`). The extraction script checks this composite key before writing the staging CSV.

## Star schema

```mermaid
erDiagram
    DimDate ||--o{ FactBankQuarterly : "Date -> ReportDate (1:*)"
    DimInstitution ||--o{ FactBankQuarterly : "BankCertificate -> BankCertificate (1:*)"
    DimDate {
        date Date PK
        int Year
        int QuarterNumber
        string YearQuarter
        int MonthNumber
        string Month
    }
    DimInstitution {
        int BankCertificate PK
        string InstitutionName
        string InstitutionDisplayName
        string State
        string StateCode
        string InstitutionClass
        string InstitutionClassDescription
        int IsActive
        string ActiveStatusLabel
        string ReferenceMatchStatus
    }
    FactBankQuarterly {
        int BankCertificate FK
        date ReportDate FK
        float Assets
        float Deposits
        float NetIncomeYTD
        float NetIncomeQuarter
        float ReportedROA
        float ReportedROE
        float ReportedNIMAnnual
        float Equity
        float Liabilities
        float CashAndBalances
    }
```

Use single-direction filtering from each dimension to the fact. Do not create a direct relationship between the dimensions. A disconnected `MetricSelector` table drives the dynamic peer comparison measure on Page 2, and `_Measures` houses all model measures in organized display folders.

| Table | Grain/key | Purpose |
|---|---|---|
| `FactBankQuarterly` | One certificate and report date | Quarterly reported financial values and institution ratios |
| `DimInstitution` | One certificate | Institution name, state, class, current active status, and reference attributes |
| `DimDate` | One calendar date | Continuous daily calendar with year, quarter, and month navigation |

`DimInstitution` is sourced from the current FDIC institution endpoint. Its attributes are not a type-2 history; state/class analysis of older periods must be described as using current reference attributes. Certificates present in financial history but absent from the current reference extract receive explicit `Financial history only` rows with blank descriptive attributes. Bank certificates are not stitched across mergers or successors.

## Date table

Create a DAX calculated table after loading the fact:

```DAX
DimDate =
VAR FirstReportDate =
    IF (
        ISBLANK ( MINX ( ALL ( FactBankQuarterly ), FactBankQuarterly[ReportDate] ) ),
        DATE ( 1900, 1, 1 ),
        DATE ( YEAR ( MINX ( ALL ( FactBankQuarterly ), FactBankQuarterly[ReportDate] ) ), 1, 1 )
    )
VAR LastReportDate =
    IF (
        ISBLANK ( MAXX ( ALL ( FactBankQuarterly ), FactBankQuarterly[ReportDate] ) ),
        DATE ( 1900, 12, 31 ),
        MAXX ( ALL ( FactBankQuarterly ), FactBankQuarterly[ReportDate] )
    )
RETURN
    ADDCOLUMNS (
        CALENDAR ( FirstReportDate, LastReportDate ),
        "Year", YEAR ( [Date] ),
        "Quarter Number", QUARTER ( [Date] ),
        "Year Quarter", FORMAT ( [Date], "yyyy" ) & "-Q" & FORMAT ( QUARTER ( [Date] ), "0" ),
        "Month Number", MONTH ( [Date] ),
        "Month", FORMAT ( [Date], "MMM" )
    )
```

Mark `DimDate[Date]` as the date column and relate it to `FactBankQuarterly[ReportDate]`.

## Fact-field treatment

- Monetary source values stay in the FDIC's source unit; no scaling or currency conversion is applied in the staging layer.
- `ASSET`, `DEP`, `EQ`, `LIAB`, `CHBAL`, and `AVASSET` are balance/average-balance measures, not additive across reporting dates.
- FDIC's `NETINC` is a reported income measure. When interpreting it as a quarter flow, use the report's year-to-date semantics: Q1 is the Q1 value; Q2–Q4 are current YTD less the immediately preceding quarter's YTD for the same certificate and year. If that preceding report is absent, leave the derived quarter flow blank rather than infer it.
- `ROA`, `ROE`, `NIMY`, and `NIMYQ` are source-reported percentage measures. Do not sum them. Any simple mean across banks must be labeled as an equally weighted institution average.
- Missing source values remain blank; blank is not equivalent to zero.

## Quality checks

1. Confirm unique `CERT × REPDTE` and unique `CERT` dimension keys.
2. Verify report dates parse as calendar quarter-end dates.
3. Check row counts against the API response metadata and extraction manifest.
4. Compare selected totals to FDIC API results using matching filters and field definitions.
5. Review missingness, negative values, and large quarter-over-quarter movements; investigate rather than silently clip or replace them.
