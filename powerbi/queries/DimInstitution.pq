let
    Source = Csv.Document(
        File.Contents(pDataFolder & "\dim_institution.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        Headers,
        {
            {"CERT", Int64.Type},
            {"NAME", type text},
            {"STNAME", type text},
            {"STALP", type text},
            {"BKCLASS", type text},
            {"ACTIVE", Int64.Type},
            {"ASSET", type number},
            {"DATEUPDT", type text},
            {"OFFICES", Int64.Type},
            {"REFERENCE_MATCH_STATUS", type text}
        },
        "en-US"
    ),
    Renamed = Table.RenameColumns(
        Typed,
        {
            {"CERT", "BankCertificate"},
            {"NAME", "InstitutionName"},
            {"STNAME", "State"},
            {"STALP", "StateCode"},
            {"BKCLASS", "InstitutionClass"},
            {"ACTIVE", "IsActive"},
            {"ASSET", "ReferenceAssets"},
            {"DATEUPDT", "ReferenceUpdatedDate"},
            {"OFFICES", "OfficeCount"},
            {"REFERENCE_MATCH_STATUS", "ReferenceMatchStatus"}
        }
    )
in
    Renamed
