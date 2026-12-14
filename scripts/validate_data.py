#!/usr/bin/env python3
"""Validate the latest FDIC staging extract and write a compact QA report."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from prepare_data import validate_financials, validate_institutions


NUMERIC_FIELDS = (
    "ASSET",
    "DEP",
    "NETINC",
    "ROA",
    "ROE",
    "NIMY",
    "NIMYQ",
    "EQ",
    "LIAB",
    "CHBAL",
    "INTINC",
    "EINTEXP",
    "NONII",
    "NONIX",
    "ELNATR",
    "AVASSET",
)
REQUIRED_POPULATED_FIELDS = ("ASSET", "DEP", "NETINC", "EINTEXP")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def numeric_summary(rows: list[dict[str, str]]) -> dict[str, dict[str, float | int]]:
    summary = {}
    for field in NUMERIC_FIELDS:
        values = []
        missing = 0
        for row in rows:
            value = row.get(field, "")
            if value == "":
                missing += 1
            else:
                try:
                    values.append(float(value))
                except ValueError as exc:
                    raise ValueError(f"{field} contains a nonnumeric value: {value!r}") from exc
        summary[field] = {
            "missing": missing,
            "nonmissing": len(values),
            "minimum": min(values) if values else None,
            "maximum": max(values) if values else None,
        }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data",
    )
    args = parser.parse_args()
    processed = args.data_dir / "processed"
    facts = read_csv(processed / "fact_bank_quarterly.csv")
    institutions = read_csv(processed / "dim_institution.csv")
    manifest = json.loads((processed / "extraction_manifest.json").read_text(encoding="utf-8"))

    validate_financials(facts)
    validate_institutions(institutions)

    report_dates = [datetime.strptime(row["REPDTE"], "%Y%m%d").date() for row in facts]
    quarter_counts = Counter(
        f"{date.year}-Q{(date.month - 1) // 3 + 1}" for date in report_dates
    )
    institution_keys = {row["CERT"] for row in institutions}
    fact_keys = {row["CERT"] for row in facts}
    unmatched_certificates = sorted(fact_keys - institution_keys)
    financial_stats = numeric_summary(facts)
    if not institutions or "REFERENCE_MATCH_STATUS" not in institutions[0]:
        raise ValueError("institution staging file is missing REFERENCE_MATCH_STATUS")
    reference_only_count = sum(
        row["REFERENCE_MATCH_STATUS"] == "Financial history only"
        for row in institutions
    )

    expected_facts = manifest["source_endpoints"]["financials"]["row_count"]
    expected_institutions = (
        manifest["source_endpoints"]["institutions"]["row_count"]
        + manifest.get("financial_certificates_without_reference", 0)
    )
    if len(facts) != expected_facts:
        raise ValueError(f"fact row count differs from manifest: {len(facts)} != {expected_facts}")
    if len(institutions) != expected_institutions:
        raise ValueError(
            "institution row count differs from manifest: "
            f"{len(institutions)} != {expected_institutions}"
        )
    if reference_only_count != manifest.get(
        "financial_certificates_without_reference", 0
    ):
        raise ValueError("reference-only institution count differs from manifest")
    if unmatched_certificates:
        raise ValueError(
            "fact certificate has no institution dimension row: "
            f"{unmatched_certificates[:10]}"
        )
    for field in REQUIRED_POPULATED_FIELDS:
        if financial_stats[field]["nonmissing"] == 0:
            raise ValueError(f"required financial field has no values: {field}")
    if any(row["ASSET"] and float(row["ASSET"]) < 0 for row in facts):
        raise ValueError("negative total assets found")
    if any(row["DEP"] and float(row["DEP"]) < 0 for row in facts):
        raise ValueError("negative total deposits found")

    report = {
        "validated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "run_id": manifest["run_id"],
        "financial_rows": len(facts),
        "institution_rows": len(institutions),
        "unique_certificates_in_fact": len(fact_keys),
        "certificates_missing_from_institution_dimension": len(unmatched_certificates),
        "financial_history_only_institutions": reference_only_count,
        "unmatched_certificate_sample": unmatched_certificates[:20],
        "report_date_min": min(report_dates).isoformat(),
        "report_date_max": max(report_dates).isoformat(),
        "report_dates": len(set(report_dates)),
        "rows_by_quarter": dict(sorted(quarter_counts.items())),
        "numeric_field_quality": financial_stats,
        "validation_status": "passed",
    }
    report_path = processed / "quality_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"QA report: {report_path}")


if __name__ == "__main__":
    main()
