# Data dictionary and preparation notes

Source fields are retained in the staging CSVs so that transformations can be traced to the FDIC API. Friendly names below are used in the Power BI model. Check the linked FDIC definitions before extending measures; field semantics can differ from a field's short label.

## `FactBankQuarterly`

| Source field | Model name | Meaning / treatment |
|---|---|---|
| `CERT` | `BankCertificate` | FDIC institution identifier; part of the fact grain |
| `REPDTE` | `ReportDate` | Quarterly report date, source format `YYYYMMDD` |
| `ASSET` | `Assets` | Total assets at report date, source unit is thousands of U.S. dollars |
| `DEP` | `Deposits` | Reported total deposits at report date, source unit is thousands of U.S. dollars |
| `NETINC` | `NetIncomeYTD` | Source net income in thousands of U.S. dollars; preserve the YTD interpretation when deriving quarter flows |
| `ROA` | `ReportedROA` | FDIC-reported annualized return on average assets |
| `ROE` | `ReportedROE` | FDIC-reported annualized return on average equity |
| `NIMY` | `ReportedNIMAnnual` | FDIC-reported net interest margin |
| `NIMYQ` | `ReportedNIMQuarterly` | FDIC-reported quarterly net interest margin |
| `EQ` | `Equity` | Reported equity balance in thousands of U.S. dollars |
| `LIAB` | `Liabilities` | Reported liabilities balance in thousands of U.S. dollars |
| `CHBAL` | `CashAndBalances` | Cash and balances field in thousands of U.S. dollars |
| `INTINC` | `InterestIncomeYTD` | Reported interest income; retain source period semantics |
| `EINTEXP` | `InterestExpenseYTD` | FDIC total interest expense; retain source period semantics |
| `NONII` | `NoninterestIncomeYTD` | Reported noninterest income; retain source period semantics |
| `NONIX` | `NoninterestExpenseYTD` | Reported noninterest expense; retain source period semantics |
| `ELNATR` | `CreditLossProvision` | Provisions for credit losses; confirm time-period semantics before trend aggregation |
| `AVASSET` | `AverageAssets` | FDIC-reported average assets |

## `DimInstitution`

| Source field | Model name | Meaning / treatment |
|---|---|---|
| `CERT` | `BankCertificate` | Primary key |
| `NAME` | `InstitutionName` | Current reference name |
| `STNAME` | `State` | State from current reference data |
| `STALP` | `StateCode` | State abbreviation |
| `BKCLASS` | `InstitutionClass` | FDIC institution class |
| `ACTIVE` | `IsActive` | Current status flag (source numeric indicator) |
| `ASSET` | `ReferenceAssets` | Current reference value; not used as a historical balance |
| `DATEUPDT` | `ReferenceUpdatedDate` | Last-updated date in the institution source |
| `OFFICES` | `OfficeCount` | Current office count, not a historical series |
| Derived | `ReferenceMatchStatus` | `Matched` for FDIC reference rows; `Financial history only` for certificates absent from the current institution endpoint |

## Source documentation

- [FDIC BankFind API](https://api.fdic.gov/banks/docs)
- [Financial field definitions](https://api.fdic.gov/banks/docs/risview_properties.yaml)
- [Institution field definitions](https://api.fdic.gov/banks/docs/institution_properties.yaml)

The FDIC financial definitions describe `ROA` and `ROE` as annualized ratios. Ratio fields are reported in percentage points (for example, `0.39` represents `0.39%`); use a literal-percent display format or convert values before using Power BI's built-in percentage format. The report should not calculate portfolio-wide ratios by averaging these bank-level percentages.
