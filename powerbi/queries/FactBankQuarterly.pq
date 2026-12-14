let
    Source = Csv.Document(
        File.Contents(pDataFolder & "\fact_bank_quarterly.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        Headers,
        {
            {"CERT", Int64.Type},
            {"REPDTE", type text},
            {"ASSET", type number},
            {"DEP", type number},
            {"NETINC", type number},
            {"ROA", type number},
            {"ROE", type number},
            {"NIMY", type number},
            {"NIMYQ", type number},
            {"EQ", type number},
            {"LIAB", type number},
            {"CHBAL", type number},
            {"INTINC", type number},
            {"EINTEXP", type number},
            {"NONII", type number},
            {"NONIX", type number},
            {"ELNATR", type number},
            {"AVASSET", type number}
        },
        "en-US"
    ),
    AddReportDate = Table.AddColumn(
        Typed,
        "ReportDate",
        each
            #date(
                Number.FromText(Text.Start([REPDTE], 4)),
                Number.FromText(Text.Range([REPDTE], 4, 2)),
                Number.FromText(Text.End([REPDTE], 2))
            ),
        type date
    ),
    Renamed = Table.RenameColumns(
        AddReportDate,
        {
            {"CERT", "BankCertificate"},
            {"ASSET", "Assets"},
            {"DEP", "Deposits"},
            {"NETINC", "NetIncomeYTD"},
            {"ROA", "ReportedROA"},
            {"ROE", "ReportedROE"},
            {"NIMY", "ReportedNIMAnnual"},
            {"NIMYQ", "ReportedNIMQuarterly"},
            {"EQ", "Equity"},
            {"LIAB", "Liabilities"},
            {"CHBAL", "CashAndBalances"},
            {"INTINC", "InterestIncomeYTD"},
            {"EINTEXP", "InterestExpenseYTD"},
            {"NONII", "NoninterestIncomeYTD"},
            {"NONIX", "NoninterestExpenseYTD"},
            {"ELNATR", "CreditLossProvision"},
            {"AVASSET", "AverageAssets"}
        }
    ),
    AddCalendarYear = Table.AddColumn(
        Renamed,
        "CalendarYear",
        each Date.Year([ReportDate]),
        Int64.Type
    ),
    GroupByBankYear = Table.Group(
        AddCalendarYear,
        {"BankCertificate", "CalendarYear"},
        {
            {
                "Rows",
                (bankYear as table) as table =>
                    let
                        Sorted = Table.Sort(bankYear, {{"ReportDate", Order.Ascending}}),
                        Indexed = Table.AddIndexColumn(Sorted, "_RowIndex", 0, 1, Int64.Type),
                        AddQuarterIncome = Table.AddColumn(
                            Indexed,
                            "NetIncomeQuarter",
                            each
                                let
                                    QuarterNumber = Date.QuarterOfYear([ReportDate]),
                                    PreviousRow =
                                        if [_RowIndex] = 0
                                        then null
                                        else Indexed{[_RowIndex] - 1},
                                    CurrentYTD = [NetIncomeYTD],
                                    PreviousYTD =
                                        if PreviousRow = null
                                        then null
                                        else PreviousRow[NetIncomeYTD]
                                in
                                    if QuarterNumber = 1 then
                                        CurrentYTD
                                    else if
                                        PreviousRow <> null
                                            and Date.QuarterOfYear(PreviousRow[ReportDate]) = QuarterNumber - 1
                                            and CurrentYTD <> null
                                            and PreviousYTD <> null
                                    then
                                        CurrentYTD - PreviousYTD
                                    else
                                        null,
                            type nullable number
                        ),
                        RemoveIndex = Table.RemoveColumns(AddQuarterIncome, {"_RowIndex"})
                    in
                        RemoveIndex,
                type table
            }
        }
    ),
    ColumnsToExpand =
        List.RemoveItems(
            Table.ColumnNames(AddCalendarYear),
            {"BankCertificate", "CalendarYear"}
        )
            & {"NetIncomeQuarter"},
    Expanded = Table.ExpandTableColumn(
        GroupByBankYear,
        "Rows",
        ColumnsToExpand,
        ColumnsToExpand
    ),
    RemoveHelperColumns = Table.RemoveColumns(Expanded, {"REPDTE", "CalendarYear"}),
    FinalTypes = Table.TransformColumnTypes(
        RemoveHelperColumns,
        {
            {"ReportDate", type date},
            {"BankCertificate", Int64.Type},
            {"Assets", type number},
            {"Deposits", type number},
            {"NetIncomeYTD", type number},
            {"ReportedROA", type number},
            {"ReportedROE", type number},
            {"ReportedNIMAnnual", type number},
            {"ReportedNIMQuarterly", type number},
            {"Equity", type number},
            {"Liabilities", type number},
            {"CashAndBalances", type number},
            {"InterestIncomeYTD", type number},
            {"InterestExpenseYTD", type number},
            {"NoninterestIncomeYTD", type number},
            {"NoninterestExpenseYTD", type number},
            {"CreditLossProvision", type number},
            {"AverageAssets", type number},
            {"NetIncomeQuarter", type number}
        },
        "en-US"
    )
in
    FinalTypes
