#!/usr/bin/env python3
"""Build the FDIC Bank Performance Power BI Project (.pbip) from repo sources."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
POWERBI_DIR = REPO_ROOT / "powerbi"
DATA_PROCESSED_DIR = REPO_ROOT / "data" / "processed"
PROJECT_NAME = "fdic_bank_performance"

SCHEMA_PBISM = (
    "https://developer.microsoft.com/json-schemas/fabric/item/"
    "semanticModel/definitionProperties/1.0.0/schema.json"
)
SCHEMA_PBIR = (
    "https://developer.microsoft.com/json-schemas/fabric/item/"
    "report/definitionProperties/2.0.0/schema.json"
)
SCHEMA_REPORT = (
    "https://developer.microsoft.com/json-schemas/fabric/item/"
    "report/definition/report/3.1.0/schema.json"
)
SCHEMA_VERSION = (
    "https://developer.microsoft.com/json-schemas/fabric/item/"
    "report/definition/versionMetadata/1.0.0/schema.json"
)
SCHEMA_PAGES = (
    "https://developer.microsoft.com/json-schemas/fabric/item/"
    "report/definition/pagesMetadata/1.0.0/schema.json"
)
SCHEMA_PAGE = (
    "https://developer.microsoft.com/json-schemas/fabric/item/"
    "report/definition/page/2.0.0/schema.json"
)
SCHEMA_VISUAL = (
    "https://developer.microsoft.com/json-schemas/fabric/item/"
    "report/definition/visualContainer/2.4.0/schema.json"
)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def parse_measures_dax(dax_path: Path) -> list[dict[str, str]]:
    """Parse powerbi/measures.dax into (folder, name, expression) records."""
    text = dax_path.read_text(encoding="utf-8")
    current_folder = "General"
    measures: list[dict[str, str]] = []
    current_name: str | None = None
    expr_lines: list[str] = []

    def flush() -> None:
        nonlocal current_name, expr_lines
        if current_name is not None:
            measures.append(
                {
                    "folder": current_folder,
                    "name": current_name,
                    "expression": "\n".join(expr_lines).strip(),
                }
            )
            current_name = None
            expr_lines = []

    prev_blank_or_comment = True
    for raw_line in text.splitlines():
        folder_match = re.match(r"^--\s*Folder:\s*(.+?)\s*$", raw_line)
        if folder_match:
            flush()
            current_folder = folder_match.group(1)
            prev_blank_or_comment = True
            continue
        header_match = re.match(r"^([A-Za-z0-9%$()_.,/ -]+?)\s*=\s*$", raw_line)
        if (
            header_match
            and prev_blank_or_comment
            and not raw_line.startswith((" ", "\t", "VAR "))
        ):
            flush()
            current_name = header_match.group(1).strip()
            prev_blank_or_comment = False
            continue
        if current_name is not None:
            expr_lines.append(raw_line)
        prev_blank_or_comment = raw_line.strip() == "" or raw_line.lstrip().startswith("--")
    flush()
    return measures


def format_string_for_measure(name: str) -> str | None:
    formats = {
        "Assets at selected report date ($B)": "$#,##0.0\"B\"",
        "Deposits at selected report date ($B)": "$#,##0.0\"B\"",
        "Institutions at selected report date": "#,##0",
        "Net income (quarter, $M)": "$#,##0.0\"M\"",
        "Net income at selected report date ($M)": "$#,##0.0\"M\"",
        "Deposit-to-asset ratio %": "0.0%",
        "Assets at prior-year report date": "$#,##0.0\"B\"",
        "Assets year-over-year change %": "+0.0%;-0.0%;0.0%",
        "Deposits at prior-year report date": "$#,##0.0\"B\"",
        "Deposits year-over-year change %": "+0.0%;-0.0%;0.0%",
        "Mean reported ROA at selected report date": "0.00\"%\"",
        "Asset rank": "#,##0",
        "Share of selected-period assets": "0.00%",
        "Median reported ROA at selected report date": "0.00\"%\"",
        "Median reported NIMY at selected report date": "0.00\"%\"",
        "Top 10 asset share": "0.0%",
        "Institutions with negative ROA": "#,##0",
        "% of institutions with negative ROA": "0.0%",
        "Selected peer metric": "#,##0.00",
        "Selected peer metric (Top 12 States)": "#,##0.00",
    }
    return formats.get(name)


def tmdl_indented_block(code: str, tabs: int = 3) -> str:
    prefix = "\t" * tabs
    return "\n".join(f"{prefix}{line}" if line else "" for line in code.splitlines())


def build_semantic_model(sm_root: Path) -> None:
    defn = sm_root / "definition"
    tables_dir = defn / "tables"
    if sm_root.exists():
        shutil.rmtree(sm_root)
    tables_dir.mkdir(parents=True, exist_ok=True)

    write_json(
        sm_root / "definition.pbism",
        {"$schema": SCHEMA_PBISM, "version": "4.2", "settings": {}},
    )

    write_text(defn / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")

    write_text(
        defn / "model.tmdl",
        "model Model\n"
        "\tculture: en-US\n"
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\n"
        "ref table DimInstitution\n"
        "ref table FactBankQuarterly\n"
        "ref table DimDate\n"
        "ref table _Measures\n"
        "ref table MetricSelector\n",
    )

    data_folder_escaped = str(DATA_PROCESSED_DIR).replace('"', '""')
    write_text(
        defn / "expressions.tmdl",
        f'expression pDataFolder = "{data_folder_escaped}" '
        'meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n',
    )

    write_text(
        defn / "relationships.tmdl",
        "relationship rel_FactBankQuarterly_DimDate\n"
        "\tfromColumn: FactBankQuarterly.ReportDate\n"
        "\ttoColumn: DimDate.Date\n"
        "\tcrossFilteringBehavior: oneDirection\n\n"
        "relationship rel_FactBankQuarterly_DimInstitution\n"
        "\tfromColumn: FactBankQuarterly.BankCertificate\n"
        "\ttoColumn: DimInstitution.BankCertificate\n"
        "\tcrossFilteringBehavior: oneDirection\n",
    )

    dim_inst_m = (POWERBI_DIR / "queries" / "DimInstitution.pq").read_text(encoding="utf-8").strip()
    dim_inst_tmdl = (
        "table DimInstitution\n\n"
        "\tcolumn BankCertificate\n"
        "\t\tdataType: int64\n"
        "\t\tisKey\n"
        "\t\tformatString: 0\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: BankCertificate\n\n"
        "\tcolumn InstitutionName\n"
        "\t\tdataType: string\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: InstitutionName\n\n"
        "\tcolumn State\n"
        "\t\tdataType: string\n"
        "\t\tdataCategory: StateOrProvince\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: State\n\n"
        "\tcolumn StateCode\n"
        "\t\tdataType: string\n"
        "\t\tdataCategory: StateOrProvince\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: StateCode\n\n"
        "\tcolumn InstitutionClass\n"
        "\t\tdataType: string\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: InstitutionClass\n\n"
        "\tcolumn IsActive\n"
        "\t\tdataType: int64\n"
        "\t\tformatString: 0\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: IsActive\n\n"
        "\tcolumn ReferenceAssets\n"
        "\t\tdataType: double\n"
        "\t\tformatString: #,##0\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: ReferenceAssets\n\n"
        "\tcolumn ReferenceUpdatedDate\n"
        "\t\tdataType: string\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: ReferenceUpdatedDate\n\n"
        "\tcolumn OfficeCount\n"
        "\t\tdataType: int64\n"
        "\t\tformatString: #,##0\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: OfficeCount\n\n"
        "\tcolumn ReferenceMatchStatus\n"
        "\t\tdataType: string\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: ReferenceMatchStatus\n\n"
        "\tcolumn InstitutionDisplayName = IF ( ISBLANK ( DimInstitution[InstitutionName] ) || DimInstitution[InstitutionName] = \"\", \"Unmatched CERT \" & FORMAT ( DimInstitution[BankCertificate], \"0\" ), DimInstitution[InstitutionName] )\n"
        "\t\tdataType: string\n"
        "\t\tsummarizeBy: none\n\n"
        "\tcolumn ActiveStatusLabel = SWITCH ( DimInstitution[IsActive], 1, \"Active\", 0, \"Inactive\", \"Unknown\" )\n"
        "\t\tdataType: string\n"
        "\t\tsummarizeBy: none\n\n"
        "\tcolumn InstitutionClassDescription = SWITCH ( DimInstitution[InstitutionClass], \"N\", \"National Bank (N)\", \"NM\", \"State Nonmember (NM)\", \"SM\", \"State Member (SM)\", \"SB\", \"Savings Bank (SB)\", \"SI\", \"Stock Savings (SI)\", \"SL\", \"Savings & Loan (SL)\", \"NC\", \"Non-Deposit Trust (NC)\", \"OI\", \"Insured Foreign Branch (OI)\", \"NS\", \"Non-Insured State (NS)\", \"Unmatched / Blank\" )\n"
        "\t\tdataType: string\n"
        "\t\tsummarizeBy: none\n\n"
        "\tpartition DimInstitution = m\n"
        "\t\tmode: import\n"
        "\t\tsource =\n"
        f"{tmdl_indented_block(dim_inst_m, 3)}\n"
    )
    write_text(tables_dir / "DimInstitution.tmdl", dim_inst_tmdl)

    fact_m = (POWERBI_DIR / "queries" / "FactBankQuarterly.pq").read_text(encoding="utf-8").strip()
    fact_cols = [
        ("BankCertificate", "int64", "0", "none"),
        ("ReportDate", "dateTime", "yyyy-mm-dd", "none"),
        ("Assets", "double", "#,##0", "sum"),
        ("Deposits", "double", "#,##0", "sum"),
        ("NetIncomeYTD", "double", "#,##0", "none"),
        ("ReportedROA", "double", "0.00", "none"),
        ("ReportedROE", "double", "0.00", "none"),
        ("ReportedNIMAnnual", "double", "0.00", "none"),
        ("ReportedNIMQuarterly", "double", "0.00", "none"),
        ("Equity", "double", "#,##0", "sum"),
        ("Liabilities", "double", "#,##0", "sum"),
        ("CashAndBalances", "double", "#,##0", "sum"),
        ("InterestIncomeYTD", "double", "#,##0", "none"),
        ("InterestExpenseYTD", "double", "#,##0", "none"),
        ("NoninterestIncomeYTD", "double", "#,##0", "none"),
        ("NoninterestExpenseYTD", "double", "#,##0", "none"),
        ("CreditLossProvision", "double", "#,##0", "none"),
        ("AverageAssets", "double", "#,##0", "none"),
        ("NetIncomeQuarter", "double", "#,##0", "sum"),
    ]
    fact_tmdl_lines = ["table FactBankQuarterly\n"]
    for col, dtype, fmt, summ in fact_cols:
        fact_tmdl_lines.append(
            f"\tcolumn {col}\n"
            f"\t\tdataType: {dtype}\n"
            f"\t\tformatString: {fmt}\n"
            f"\t\tsummarizeBy: {summ}\n"
            f"\t\tsourceColumn: {col}\n"
        )
    fact_tmdl_lines.append(
        "\tpartition FactBankQuarterly = m\n"
        "\t\tmode: import\n"
        "\t\tsource =\n"
        f"{tmdl_indented_block(fact_m, 3)}\n"
    )
    write_text(tables_dir / "FactBankQuarterly.tmdl", "\n".join(fact_tmdl_lines))

    dim_date_dax = (
        "VAR FirstReportDate =\n"
        "    DATE ( YEAR ( MINX ( ALL ( FactBankQuarterly ), FactBankQuarterly[ReportDate] ) ), 1, 1 )\n"
        "VAR LastReportDate =\n"
        "    MAXX ( ALL ( FactBankQuarterly ), FactBankQuarterly[ReportDate] )\n"
        "RETURN\n"
        "    ADDCOLUMNS (\n"
        "        CALENDAR ( FirstReportDate, LastReportDate ),\n"
        "        \"Year\", YEAR ( [Date] ),\n"
        "        \"Quarter Number\", QUARTER ( [Date] ),\n"
        "        \"Year Quarter\", FORMAT ( [Date], \"yyyy\" ) & \"-Q\" & FORMAT ( QUARTER ( [Date] ), \"0\" ),\n"
        "        \"Year Quarter Sort\", YEAR ( [Date] ) * 10 + QUARTER ( [Date] ),\n"
        "        \"Month Number\", MONTH ( [Date] ),\n"
        "        \"Month\", FORMAT ( [Date], \"MMM\" )\n"
        "    )"
    )
    dim_date_tmdl = (
        "table DimDate\n"
        "\tdataCategory: Time\n\n"
        "\tcolumn Date\n"
        "\t\tdataType: dateTime\n"
        "\t\tisKey\n"
        "\t\tformatString: yyyy-mm-dd\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: [Date]\n\n"
        "\tcolumn Year\n"
        "\t\tdataType: int64\n"
        "\t\tformatString: 0\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: [Year]\n\n"
        "\tcolumn 'Quarter Number'\n"
        "\t\tdataType: int64\n"
        "\t\tformatString: 0\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: [Quarter Number]\n\n"
        "\tcolumn 'Year Quarter'\n"
        "\t\tdataType: string\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsortByColumn: 'Year Quarter Sort'\n"
        "\t\tsourceColumn: [Year Quarter]\n\n"
        "\tcolumn 'Year Quarter Sort'\n"
        "\t\tdataType: int64\n"
        "\t\tisHidden\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: [Year Quarter Sort]\n\n"
        "\tcolumn 'Month Number'\n"
        "\t\tdataType: int64\n"
        "\t\tformatString: 0\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: [Month Number]\n\n"
        "\tcolumn Month\n"
        "\t\tdataType: string\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsortByColumn: 'Month Number'\n"
        "\t\tsourceColumn: [Month]\n\n"
        "\tpartition DimDate = calculated\n"
        "\t\tmode: import\n"
        "\t\tsource =\n"
        f"{tmdl_indented_block(dim_date_dax, 3)}\n"
    )
    write_text(tables_dir / "DimDate.tmdl", dim_date_tmdl)

    metric_selector_dax = (
        "DATATABLE (\n"
        "    \"Metric\", STRING,\n"
        "    \"SortOrder\", INTEGER,\n"
        "    {\n"
        "        { \"Assets ($B)\", 1 },\n"
        "        { \"Deposits ($B)\", 2 },\n"
        "        { \"Median ROA (%)\", 3 },\n"
        "        { \"Median NIMY (%)\", 4 }\n"
        "    }\n"
        ")"
    )
    metric_selector_tmdl = (
        "table MetricSelector\n\n"
        "\tcolumn Metric\n"
        "\t\tdataType: string\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsortByColumn: SortOrder\n"
        "\t\tsourceColumn: [Metric]\n\n"
        "\tcolumn SortOrder\n"
        "\t\tdataType: int64\n"
        "\t\tisHidden\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: [SortOrder]\n\n"
        "\tpartition MetricSelector = calculated\n"
        "\t\tmode: import\n"
        "\t\tsource =\n"
        f"{tmdl_indented_block(metric_selector_dax, 3)}\n"
    )
    write_text(tables_dir / "MetricSelector.tmdl", metric_selector_tmdl)

    measures = parse_measures_dax(POWERBI_DIR / "measures.dax")
    m_lines = ["table _Measures\n"]
    for m in measures:
        name = m["name"]
        quoted_name = f"'{name}'" if re.search(r"[^A-Za-z0-9_]", name) else name
        m_lines.append(f"\tmeasure {quoted_name} =")
        m_lines.append(tmdl_indented_block(m["expression"], 3))
        fmt = format_string_for_measure(name)
        if fmt:
            m_lines.append(f"\t\tformatString: {fmt}")
        m_lines.append(f"\t\tdisplayFolder: {m['folder']}\n")
    m_lines.append(
        "\tcolumn Dummy\n"
        "\t\tdataType: int64\n"
        "\t\tisHidden\n"
        "\t\tsummarizeBy: none\n"
        "\t\tsourceColumn: [Value]\n\n"
        "\tpartition _Measures = calculated\n"
        "\t\tmode: import\n"
        "\t\tsource = { 0 }\n"
    )
    write_text(tables_dir / "_Measures.tmdl", "\n".join(m_lines))


def col_field(entity: str, prop: str) -> dict:
    return {
        "field": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def meas_field(entity: str, prop: str) -> dict:
    return {
        "field": {
            "Measure": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def lit(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def title_obj(text: str) -> list[dict]:
    return [
        {
            "properties": {
                "show": lit("true"),
                "text": lit(f"'{text}'"),
            }
        }
    ]


def make_textbox(name: str, x: int, y: int, w: int, h: int, z: int, title: str, subtitle: str | None = None) -> dict:
    paragraphs = [
        {
            "textRuns": [
                {
                    "value": title,
                    "textStyle": {
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": "15px",
                        "fontWeight": "bold",
                        "color": "#1D2A3A",
                    },
                }
            ],
            "horizontalTextAlignment": "left",
        }
    ]
    if subtitle:
        paragraphs.append(
            {
                "textRuns": [
                    {
                        "value": subtitle,
                        "textStyle": {
                            "fontFamily": "Segoe UI",
                            "fontSize": "11px",
                            "color": "#526377",
                        },
                    }
                ],
                "horizontalTextAlignment": "left",
            }
        )
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
            "drillFilterOtherVisuals": True,
        },
    }


def make_slicer(name: str, x: int, y: int, w: int, h: int, z: int, entity: str, prop: str, header_title: str) -> dict:
    proj = col_field(entity, prop)
    proj["active"] = True
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [proj]}}},
            "objects": {
                "data": [{"properties": {"mode": lit("'Dropdown'")}}],
                "header": [{"properties": {"show": lit("true"), "text": lit(f"'{header_title}'")}}],
            },
            "drillFilterOtherVisuals": True,
        },
    }


def make_card(name: str, x: int, y: int, w: int, h: int, z: int, measure_name: str, label_override: str | None = None, hide_category: bool = False, font_size: int = 21) -> dict:
    proj = meas_field("_Measures", measure_name)
    if label_override:
        proj["displayName"] = label_override
    objs: dict = {
        "labels": [{"properties": {"fontSize": lit(f"{font_size}D")}}]
    }
    if hide_category:
        objs["categoryLabels"] = [{"properties": {"show": lit("false")}}]
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj]}}},
            "objects": objs,
            "drillFilterOtherVisuals": True,
        },
    }


def make_chart(
    name: str,
    visual_type: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    title: str,
    category: tuple[str, str],
    y_measures: list[tuple[str, str]],
    y2_measures: list[tuple[str, str]] | None = None,
    sort_col: tuple[str, str] | None = None,
    sort_measure: str | None = None,
    sort_desc: bool = False,
    top_n_col: tuple[str, str, str, int] | None = None,
) -> dict:
    cat_proj = col_field(*category)
    cat_proj["active"] = True
    query_state: dict = {
        "Category": {"projections": [cat_proj]},
        "Y": {
            "projections": [
                {**meas_field("_Measures", m), "displayName": label}
                for m, label in y_measures
            ]
        },
    }
    if y2_measures:
        query_state["Y2"] = {
            "projections": [
                {**meas_field("_Measures", m), "displayName": label}
                for m, label in y2_measures
            ]
        }

    query: dict = {"queryState": query_state}
    if sort_col:
        query["sortDefinition"] = {
            "sort": [
                {
                    "field": col_field(*sort_col)["field"],
                    "direction": "Descending" if sort_desc else "Ascending",
                }
            ],
            "isDefaultSort": True,
        }
    elif sort_measure:
        query["sortDefinition"] = {
            "sort": [
                {
                    "field": meas_field("_Measures", sort_measure)["field"],
                    "direction": "Descending" if sort_desc else "Ascending",
                }
            ],
            "isDefaultSort": True,
        }

    res: dict = {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": visual_type,
            "query": query,
            "objects": {
                "title": title_obj(title),
                "legend": [{"properties": {"show": lit("true")}}],
            },
            "drillFilterOtherVisuals": True,
        },
    }
    if top_n_col:
        ent, prop, order_measure, count = top_n_col
        res["filterConfig"] = {
            "filters": [
                {
                    "name": f"topn_{name}",
                    "type": "TopN",
                    "howCreated": "User",
                    "field": col_field(ent, prop)["field"],
                    "filter": {
                        "Version": 2,
                        "From": [
                            {"Name": "d", "Entity": ent, "Type": 0},
                            {"Name": "m", "Entity": "_Measures", "Type": 0},
                        ],
                        "Where": [
                            {
                                "Condition": {
                                    "In": {
                                        "Expressions": [
                                            {
                                                "Column": {
                                                    "Expression": {"SourceRef": {"Source": "d"}},
                                                    "Property": prop,
                                                }
                                            }
                                        ],
                                        "Table": {
                                            "Top": {
                                                "Count": count,
                                                "From": [{"Name": "d1", "Entity": ent, "Type": 0}],
                                                "OrderBy": [
                                                    {
                                                        "Direction": 2,
                                                        "Expression": {
                                                            "Measure": {
                                                                "Expression": {"SourceRef": {"Source": "m"}},
                                                                "Property": order_measure,
                                                            }
                                                        },
                                                    }
                                                ],
                                            }
                                        },
                                    }
                                }
                            }
                        ],
                    },
                }
            ]
        }
    return res


def make_scatter(name: str, x: int, y: int, w: int, h: int, z: int, title: str) -> dict:
    cat = col_field("DimInstitution", "InstitutionDisplayName")
    cat["active"] = True
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "scatterChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [cat]},
                    "Series": {"projections": [col_field("DimInstitution", "InstitutionClass")]},
                    "X": {"projections": [{**meas_field("_Measures", "Assets at selected report date ($B)"), "displayName": "Assets ($B)"}]},
                    "Y": {"projections": [{**meas_field("_Measures", "Median reported ROA at selected report date"), "displayName": "Reported ROA (%)"}]},
                    "Tooltips": {
                        "projections": [
                            {**meas_field("_Measures", "Deposits at selected report date ($B)"), "displayName": "Deposits ($B)"},
                            {**meas_field("_Measures", "Median reported NIMY at selected report date"), "displayName": "Reported NIMY (%)"},
                            col_field("DimInstitution", "StateCode"),
                        ]
                    },
                }
            },
            "objects": {
                "title": title_obj(title),
                "categoryAxis": [{"properties": {"axisScale": lit("'Log'")}}],
                "legend": [{"properties": {"show": lit("true")}}],
            },
            "drillFilterOtherVisuals": True,
        },
    }


def make_table(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    title: str,
    columns: list[tuple[str, str, str, str]],
    sort_by: tuple[str, str, str, bool],
) -> dict:
    projections = []
    for kind, ent, prop, label in columns:
        p = col_field(ent, prop) if kind == "col" else meas_field(ent, prop)
        p["displayName"] = label
        projections.append(p)
    skind, sent, sprop, sdesc = sort_by
    sfield = col_field(sent, sprop)["field"] if skind == "col" else meas_field(sent, sprop)["field"]
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "tableEx",
            "query": {
                "queryState": {"Values": {"projections": projections}},
                "sortDefinition": {
                    "sort": [
                        {
                            "field": sfield,
                            "direction": "Descending" if sdesc else "Ascending",
                        }
                    ],
                    "isDefaultSort": True,
                },
            },
            "objects": {
                "title": title_obj(title),
            },
            "drillFilterOtherVisuals": True,
        },
    }


def build_report(report_root: Path) -> None:
    defn = report_root / "definition"
    pages_dir = defn / "pages"
    static_reg = report_root / "StaticResources" / "RegisteredResources"
    if report_root.exists():
        shutil.rmtree(report_root)
    pages_dir.mkdir(parents=True, exist_ok=True)
    static_reg.mkdir(parents=True, exist_ok=True)

    shutil.copy2(POWERBI_DIR / "theme.json", static_reg / "theme.json")

    write_json(
        report_root / "definition.pbir",
        {
            "$schema": SCHEMA_PBIR,
            "version": "4.0",
            "datasetReference": {"byPath": {"path": f"../{PROJECT_NAME}.SemanticModel"}},
        },
    )
    write_json(
        defn / "version.json",
        {"$schema": SCHEMA_VERSION, "version": "2.0.0"},
    )
    write_json(
        defn / "report.json",
        {
            "$schema": SCHEMA_REPORT,
            "themeCollection": {
                "baseTheme": {
                    "name": "CY26SU11",
                    "reportVersionAtImport": {"visual": "2.6.0", "report": "3.1.0", "page": "2.0.0"},
                    "type": "SharedResources",
                },
                "customTheme": {
                    "name": "theme.json",
                    "reportVersionAtImport": {"visual": "2.6.0", "report": "3.1.0", "page": "2.0.0"},
                    "type": "RegisteredResources",
                },
            },
            "resourcePackages": [
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [{"name": "theme.json", "path": "theme.json", "type": "CustomTheme"}],
                }
            ],
            "settings": {"useStylableVisualContainerHeader": True},
        },
    )

    pages_meta = [
        ("p1_overview", "Executive Overview"),
        ("p2_peers", "Bank & Peer Performance"),
        ("p3_trends", "Trends & Risk Signals"),
        ("p4_profile", "Institution Profile"),
    ]
    write_json(
        pages_dir / "pages.json",
        {
            "$schema": SCHEMA_PAGES,
            "pageOrder": [p[0] for p in pages_meta],
            "activePageName": "p1_overview",
        },
    )

    def save_page(page_id: str, display_name: str, visuals: list[dict], extra: dict | None = None) -> None:
        pdir = pages_dir / page_id
        vdir = pdir / "visuals"
        vdir.mkdir(parents=True, exist_ok=True)
        page_json = {
            "$schema": SCHEMA_PAGE,
            "name": page_id,
            "displayName": display_name,
            "displayOption": "FitToPage",
            "height": 720,
            "width": 1280,
        }
        if extra:
            page_json.update(extra)
        write_json(pdir / "page.json", page_json)
        for v in visuals:
            write_json(vdir / v["name"] / "visual.json", v)

    # Page 1: Executive Overview
    p1_visuals = [
        make_textbox(
            "p1_header", 16, 12, 960, 48, 0,
            "FDIC Bank Performance & Peer Benchmarking — Executive Overview",
            "U.S. FDIC-insured institutions (2015-Q1 to 2026-Q3) | Monetary values converted from $thousands | Descriptive analysis",
        ),
        make_card("p1_date_badge", 988, 12, 276, 48, 1, "Selected report date label", hide_category=True, font_size=13),
        make_slicer("p1_sl_quarter", 16, 68, 290, 52, 2, "DimDate", "Year Quarter", "Report Quarter"),
        make_slicer("p1_sl_class", 318, 68, 340, 52, 3, "DimInstitution", "InstitutionClassDescription", "Institution Class (Current Ref)"),
        make_slicer("p1_sl_state", 670, 68, 290, 52, 4, "DimInstitution", "StateCode", "State (Current Ref)"),
        make_slicer("p1_sl_active", 972, 68, 292, 52, 5, "DimInstitution", "ActiveStatusLabel", "Current Active Status"),
        make_card("p1_kpi_assets", 16, 128, 240, 88, 6, "Assets at selected report date ($B)", "Total Assets ($B)"),
        make_card("p1_kpi_deposits", 268, 128, 240, 88, 7, "Deposits at selected report date ($B)", "Total Deposits ($B)"),
        make_card("p1_kpi_inst", 520, 128, 240, 88, 8, "Institutions at selected report date", "Reporting Institutions"),
        make_card("p1_kpi_roa", 772, 128, 240, 88, 9, "Median reported ROA at selected report date", "Median Bank ROA"),
        make_card("p1_kpi_top10", 1024, 128, 240, 88, 10, "Top 10 asset share", "Top 10 Asset Share"),
        make_chart(
            "p1_ch_bal_trend", "lineChart", 16, 226, 618, 235, 11,
            "Quarterly Balance-Sheet Scale: Total Assets & Deposits ($B)",
            ("DimDate", "Year Quarter"),
            [("Assets at selected report date ($B)", "Total Assets ($B)"), ("Deposits at selected report date ($B)", "Total Deposits ($B)")],
            sort_col=("DimDate", "Year Quarter Sort"),
        ),
        make_chart(
            "p1_ch_yoy", "lineChart", 646, 226, 618, 235, 12,
            "Year-over-Year Nominal Growth: Assets vs. Deposits (%)",
            ("DimDate", "Year Quarter"),
            [("Assets year-over-year change %", "Assets YoY %"), ("Deposits year-over-year change %", "Deposits YoY %")],
            sort_col=("DimDate", "Year Quarter Sort"),
        ),
        make_chart(
            "p1_ch_class_assets", "clusteredBarChart", 16, 471, 618, 237, 13,
            "Selected-Quarter Assets ($B) by Charter Class (Current Ref)",
            ("DimInstitution", "InstitutionClassDescription"),
            [("Assets at selected report date ($B)", "Assets ($B)")],
            sort_measure="Assets at selected report date ($B)",
            sort_desc=True,
        ),
        make_table(
            "p1_tbl_top_banks", 646, 471, 618, 237, 14,
            "Largest Institutions at Selected Report Date",
            [
                ("meas", "_Measures", "Asset rank", "Rank"),
                ("col", "DimInstitution", "InstitutionDisplayName", "Institution"),
                ("col", "DimInstitution", "StateCode", "State"),
                ("col", "DimInstitution", "InstitutionClass", "Class"),
                ("meas", "_Measures", "Assets at selected report date ($B)", "Assets ($B)"),
                ("meas", "_Measures", "Share of selected-period assets", "Asset Share"),
                ("meas", "_Measures", "Median reported ROA at selected report date", "ROA"),
            ],
            ("meas", "_Measures", "Assets at selected report date ($B)", True),
        ),
    ]
    save_page("p1_overview", "Executive Overview", p1_visuals)

    # Page 2: Bank & Peer Performance
    p2_visuals = [
        make_textbox(
            "p2_header", 16, 12, 960, 48, 0,
            "Bank & Peer Performance — Charter Class, State & Scale Benchmarking",
            "State & class reflect current FDIC reference attributes | Right-click an institution row to drill through to Institution Profile",
        ),
        make_card("p2_date_badge", 988, 12, 276, 48, 1, "Selected report date label", hide_category=True, font_size=13),
        make_slicer("p2_sl_metric", 16, 68, 290, 52, 2, "MetricSelector", "Metric", "Comparison Metric"),
        make_slicer("p2_sl_quarter", 318, 68, 290, 52, 3, "DimDate", "Year Quarter", "Report Quarter"),
        make_slicer("p2_sl_class", 620, 68, 340, 52, 4, "DimInstitution", "InstitutionClassDescription", "Institution Class"),
        make_slicer("p2_sl_state", 972, 68, 292, 52, 5, "DimInstitution", "StateCode", "State"),
        make_chart(
            "p2_ch_class_peer", "clusteredBarChart", 16, 128, 420, 280, 6,
            "Peer Comparison by Charter Class (Dynamic Metric)",
            ("DimInstitution", "InstitutionClassDescription"),
            [("Selected peer metric", "Selected Metric")],
            sort_measure="Selected peer metric",
            sort_desc=True,
        ),
        make_chart(
            "p2_ch_state_peer", "clusteredBarChart", 16, 418, 420, 290, 7,
            "Top 12 States by Selected Metric (Current Ref)",
            ("DimInstitution", "StateCode"),
            [("Selected peer metric (Top 12 States)", "Selected Metric")],
            sort_measure="Selected peer metric (Top 12 States)",
            sort_desc=True,
        ),
        make_scatter(
            "p2_ch_scatter", 448, 128, 816, 290, 8,
            "Assets ($B, Log Scale) vs. Reported ROA (%) by Institution & Class",
        ),
        make_table(
            "p2_tbl_ranking", 448, 428, 816, 280, 9,
            "Institution Peer Ranking at Selected Report Date",
            [
                ("meas", "_Measures", "Asset rank", "Rank"),
                ("col", "DimInstitution", "InstitutionDisplayName", "Institution"),
                ("col", "DimInstitution", "StateCode", "State"),
                ("col", "DimInstitution", "InstitutionClass", "Class"),
                ("meas", "_Measures", "Assets at selected report date ($B)", "Assets ($B)"),
                ("meas", "_Measures", "Deposits at selected report date ($B)", "Deposits ($B)"),
                ("meas", "_Measures", "Share of selected-period assets", "Asset Share"),
                ("meas", "_Measures", "Median reported ROA at selected report date", "ROA"),
                ("meas", "_Measures", "Median reported NIMY at selected report date", "NIMY"),
            ],
            ("meas", "_Measures", "Assets at selected report date ($B)", True),
        ),
    ]
    save_page("p2_peers", "Bank & Peer Performance", p2_visuals)

    # Page 3: Trends & Risk Signals
    p3_visuals = [
        make_textbox(
            "p3_header", 16, 12, 960, 48, 0,
            "Trends & Risk Signals — Typical-Bank Margins, Negative-ROA Count & Concentration",
            "Medians avoid distortion from extreme source ratios | Quarterly net income derived from YTD NETINC when consecutive quarters exist",
        ),
        make_card("p3_date_badge", 988, 12, 276, 48, 1, "Selected report date label", hide_category=True, font_size=13),
        make_slicer("p3_sl_quarter", 16, 68, 290, 52, 2, "DimDate", "Year Quarter", "Report Quarter"),
        make_slicer("p3_sl_class", 318, 68, 340, 52, 3, "DimInstitution", "InstitutionClassDescription", "Institution Class"),
        make_slicer("p3_sl_state", 670, 68, 290, 52, 4, "DimInstitution", "StateCode", "State"),
        make_slicer("p3_sl_active", 972, 68, 292, 52, 5, "DimInstitution", "ActiveStatusLabel", "Current Active Status"),
        make_card("p3_kpi_roa", 16, 128, 240, 88, 6, "Median reported ROA at selected report date", "Median Bank ROA"),
        make_card("p3_kpi_nimy", 268, 128, 240, 88, 7, "Median reported NIMY at selected report date", "Median Bank NIMY"),
        make_card("p3_kpi_neg_cnt", 520, 128, 240, 88, 8, "Institutions with negative ROA", "Negative-ROA Banks"),
        make_card("p3_kpi_neg_pct", 772, 128, 240, 88, 9, "% of institutions with negative ROA", "Negative-ROA Share"),
        make_card("p3_kpi_ni", 1024, 128, 240, 88, 10, "Net income at selected report date ($M)", "Quarter Net Income ($M)"),
        make_chart(
            "p3_ch_margins", "lineChart", 16, 226, 618, 235, 11,
            "Quarterly Median Bank-Reported ROA & NIMY (Percentage Points)",
            ("DimDate", "Year Quarter"),
            [("Median reported ROA at selected report date", "Median ROA"), ("Median reported NIMY at selected report date", "Median NIMY")],
            sort_col=("DimDate", "Year Quarter Sort"),
        ),
        make_chart(
            "p3_ch_neg_roa", "lineClusteredColumnComboChart", 646, 226, 618, 235, 12,
            "Negative-ROA Institutions (Count) & Share of Reporters (%)",
            ("DimDate", "Year Quarter"),
            [("Institutions with negative ROA", "Negative-ROA Count")],
            y2_measures=[("% of institutions with negative ROA", "Negative-ROA Share %")],
            sort_col=("DimDate", "Year Quarter Sort"),
        ),
        make_chart(
            "p3_ch_top10_share", "lineChart", 16, 471, 618, 237, 13,
            "Top-10 Institution Asset Share Over Time (%)",
            ("DimDate", "Year Quarter"),
            [("Top 10 asset share", "Top 10 Asset Share %")],
            sort_col=("DimDate", "Year Quarter Sort"),
        ),
        make_chart(
            "p3_ch_net_income", "clusteredColumnChart", 646, 471, 618, 237, 14,
            "Derived Quarterly Net Income Flow ($M, from YTD NETINC)",
            ("DimDate", "Year Quarter"),
            [("Net income (quarter, $M)", "Quarter Net Income ($M)")],
            sort_col=("DimDate", "Year Quarter Sort"),
        ),
    ]
    save_page("p3_trends", "Trends & Risk Signals", p3_visuals)

    # Page 4: Institution Profile (Drill-Through)
    p4_visuals = [
        make_textbox(
            "p4_header", 16, 12, 960, 48, 0,
            "Institution Profile — Single-Bank Longitudinal Drill-Through",
            "Drill through from any institution table or scatter visual to inspect longitudinal balance-sheet and earnings trends",
        ),
        make_card("p4_date_badge", 988, 12, 276, 48, 1, "Selected report date label", hide_category=True, font_size=13),
        make_card("p4_kpi_assets", 16, 68, 240, 88, 2, "Assets at selected report date ($B)", "Latest Assets ($B)"),
        make_card("p4_kpi_deposits", 268, 68, 240, 88, 3, "Deposits at selected report date ($B)", "Latest Deposits ($B)"),
        make_card("p4_kpi_dep_ratio", 520, 68, 240, 88, 4, "Deposit-to-asset ratio %", "Deposit / Asset Ratio"),
        make_card("p4_kpi_roa", 772, 68, 240, 88, 5, "Median reported ROA at selected report date", "Reported ROA"),
        make_card("p4_kpi_nimy", 1024, 68, 240, 88, 6, "Median reported NIMY at selected report date", "Reported NIMY"),
        make_chart(
            "p4_ch_bal", "lineChart", 16, 166, 618, 260, 7,
            "Institution Quarterly Assets & Deposits ($B)",
            ("DimDate", "Year Quarter"),
            [("Assets at selected report date ($B)", "Assets ($B)"), ("Deposits at selected report date ($B)", "Deposits ($B)")],
            sort_col=("DimDate", "Year Quarter Sort"),
        ),
        make_chart(
            "p4_ch_income_roa", "lineClusteredColumnComboChart", 646, 166, 618, 260, 8,
            "Derived Quarterly Net Income ($M) & Reported ROA (%)",
            ("DimDate", "Year Quarter"),
            [("Net income (quarter, $M)", "Quarter Net Income ($M)")],
            y2_measures=[("Median reported ROA at selected report date", "Reported ROA")],
            sort_col=("DimDate", "Year Quarter Sort"),
        ),
        make_table(
            "p4_tbl_history", 16, 436, 1248, 272, 9,
            "Institution Quarterly Reporting Ledger",
            [
                ("col", "DimDate", "Year Quarter", "Quarter"),
                ("col", "DimInstitution", "InstitutionDisplayName", "Institution"),
                ("col", "DimInstitution", "StateCode", "State"),
                ("col", "DimInstitution", "InstitutionClass", "Class"),
                ("meas", "_Measures", "Assets at selected report date ($B)", "Assets ($B)"),
                ("meas", "_Measures", "Deposits at selected report date ($B)", "Deposits ($B)"),
                ("meas", "_Measures", "Deposit-to-asset ratio %", "Dep / Assets"),
                ("meas", "_Measures", "Net income (quarter, $M)", "Net Income ($M)"),
                ("meas", "_Measures", "Median reported ROA at selected report date", "ROA"),
                ("meas", "_Measures", "Median reported NIMY at selected report date", "NIMY"),
            ],
            ("col", "DimDate", "Year Quarter Sort", True),
        ),
    ]
    p4_extra = {
        "pageBinding": {"name": "p4_drillthrough_binding", "type": "Drillthrough"},
        "filterConfig": {
            "filters": [
                {
                    "name": "p4_dt_inst",
                    "type": "Categorical",
                    "howCreated": "Drillthrough",
                    "field": col_field("DimInstitution", "InstitutionDisplayName")["field"],
                }
            ]
        },
    }
    save_page("p4_profile", "Institution Profile", p4_visuals, extra=p4_extra)


def main() -> None:
    write_json(
        POWERBI_DIR / f"{PROJECT_NAME}.pbip",
        {
            "version": "1.0",
            "artifacts": [{"report": {"path": f"{PROJECT_NAME}.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    build_semantic_model(POWERBI_DIR / f"{PROJECT_NAME}.SemanticModel")
    build_report(POWERBI_DIR / f"{PROJECT_NAME}.Report")
    print(f"Built Power BI project at {POWERBI_DIR / (PROJECT_NAME + '.pbip')}")


if __name__ == "__main__":
    main()
