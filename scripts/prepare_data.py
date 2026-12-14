#!/usr/bin/env python3
"""Extract FDIC BankFind API snapshots and create Power BI staging CSVs."""

from __future__ import annotations

import argparse
import calendar
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API_ROOT = "https://api.fdic.gov/banks"
PAGE_SIZE = 10_000
FINANCIAL_FIELDS = (
    "CERT",
    "REPDTE",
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
INSTITUTION_FIELDS = (
    "CERT",
    "NAME",
    "STNAME",
    "STALP",
    "BKCLASS",
    "ACTIVE",
    "ASSET",
    "DATEUPDT",
    "OFFICES",
)
INSTITUTION_STAGING_FIELDS = INSTITUTION_FIELDS + ("REFERENCE_MATCH_STATUS",)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", default="2015-01-01")
    parser.add_argument("--end-date", default="2026-12-31")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data",
    )
    args = parser.parse_args()
    try:
        start = datetime.strptime(args.start_date, "%Y-%m-%d").date()
        end = datetime.strptime(args.end_date, "%Y-%m-%d").date()
    except ValueError as exc:
        parser.error(f"dates must use YYYY-MM-DD format: {exc}")
    if start > end:
        parser.error("--start-date must not be later than --end-date")
    return args


def fetch_page(
    endpoint: str,
    filters: str,
    fields: tuple[str, ...],
    offset: int,
) -> tuple[bytes, dict]:
    params = {
        "filters": filters,
        "fields": ",".join(fields),
        "limit": PAGE_SIZE,
        "offset": offset,
        "format": "json",
    }
    request = Request(
        f"{API_ROOT}/{endpoint}?{urlencode(params)}",
        headers={"User-Agent": "FDIC-Bank-Performance-Portfolio/1.0"},
    )
    try:
        with urlopen(request, timeout=90) as response:
            raw = response.read()
    except (HTTPError, URLError, TimeoutError) as exc:
        raise RuntimeError(f"FDIC request failed for {endpoint} offset {offset}: {exc}") from exc

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"FDIC returned invalid JSON for {endpoint} offset {offset}"
        ) from exc
    if not isinstance(payload.get("data"), list) or not isinstance(
        payload.get("meta"), dict
    ):
        raise RuntimeError(
            f"FDIC response has an unexpected shape for {endpoint} offset {offset}"
        )
    return raw, payload


def extract_endpoint(
    endpoint: str,
    filters: str,
    fields: tuple[str, ...],
    raw_dir: Path,
) -> tuple[list[dict], dict]:
    records: list[dict] = []
    offset = 0
    total: int | None = None
    page_count = 0
    index_name = None
    index_timestamp = None

    while total is None or offset < total:
        raw, payload = fetch_page(endpoint, filters, fields, offset)
        page_path = raw_dir / endpoint / f"offset_{offset:07d}.json"
        page_path.parent.mkdir(parents=True, exist_ok=True)
        page_path.write_bytes(raw)

        page_records = payload["data"]
        meta = payload["meta"]
        response_total = int(meta.get("total", 0))
        if total is None:
            total = response_total
            index = meta.get("index", {})
            index_name = index.get("name")
            index_timestamp = index.get("createTimestamp")
        elif response_total != total:
            raise RuntimeError(
                f"FDIC result count changed while paging {endpoint}: "
                f"expected {total}, received {response_total}"
            )
        if not page_records and offset < total:
            raise RuntimeError(
                f"FDIC returned an empty page before the end of {endpoint} "
                f"(offset {offset}, total {total})"
            )

        for item in page_records:
            row = item.get("data")
            if not isinstance(row, dict):
                raise RuntimeError(
                    f"FDIC returned a malformed record for {endpoint} offset {offset}"
                )
            records.append(row)

        page_count += 1
        offset += len(page_records)
        print(f"{endpoint}: retrieved {min(offset, total)} of {total} records")

    return records, {
        "row_count": len(records),
        "expected_row_count": total,
        "page_count": page_count,
        "index_name": index_name,
        "index_create_timestamp": index_timestamp,
    }


def write_csv(path: Path, fields: tuple[str, ...], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    field: row.get(field) if row.get(field) is not None else ""
                    for field in fields
                }
            )


def validate_financials(rows: list[dict]) -> None:
    seen: set[tuple[str, str]] = set()
    for row in rows:
        cert = row.get("CERT")
        report_date = row.get("REPDTE")
        if cert in (None, "") or not report_date:
            raise ValueError("financial record is missing CERT or REPDTE")
        if len(str(report_date)) != 8 or not str(report_date).isdigit():
            raise ValueError(f"invalid REPDTE value: {report_date!r}")
        try:
            parsed_date = datetime.strptime(str(report_date), "%Y%m%d").date()
        except ValueError as exc:
            raise ValueError(f"invalid REPDTE value: {report_date!r}") from exc
        if (
            parsed_date.month not in (3, 6, 9, 12)
            or parsed_date.day != calendar.monthrange(parsed_date.year, parsed_date.month)[1]
        ):
            raise ValueError(f"REPDTE is not a quarter end: {report_date!r}")
        key = (str(cert), str(report_date))
        if key in seen:
            raise ValueError(f"duplicate financial grain CERT × REPDTE: {key}")
        seen.add(key)


def validate_institutions(rows: list[dict]) -> None:
    seen: set[str] = set()
    for row in rows:
        cert = row.get("CERT")
        if cert in (None, ""):
            raise ValueError("institution record is missing CERT")
        key = str(cert)
        if key in seen:
            raise ValueError(f"duplicate institution key CERT: {key}")
        seen.add(key)


def build_institution_dimension(
    institution_rows: list[dict],
    financial_rows: list[dict],
) -> list[dict]:
    dimension = [
        {**row, "REFERENCE_MATCH_STATUS": "Matched"}
        for row in institution_rows
    ]
    reference_certificates = {str(row["CERT"]) for row in institution_rows}
    financial_certificates = {str(row["CERT"]) for row in financial_rows}
    missing_certificates = sorted(
        financial_certificates - reference_certificates,
        key=int,
    )
    for certificate in missing_certificates:
        dimension.append(
            {
                **{field: "" for field in INSTITUTION_FIELDS},
                "CERT": certificate,
                "REFERENCE_MATCH_STATUS": "Financial history only",
            }
        )
    return dimension


def main() -> None:
    args = parse_args()
    start = datetime.strptime(args.start_date, "%Y-%m-%d").date()
    end = datetime.strptime(args.end_date, "%Y-%m-%d").date()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_dir = args.output_dir / "raw" / run_id
    processed_dir = args.output_dir / "processed"
    filters = (
        f"REPDTE:[{start.strftime('%Y%m%d')} TO {end.strftime('%Y%m%d')}]"
    )

    financial_rows, financial_meta = extract_endpoint(
        "financials", filters, FINANCIAL_FIELDS, raw_dir
    )
    institution_rows, institution_meta = extract_endpoint(
        "institutions", "", INSTITUTION_FIELDS, raw_dir
    )
    institution_dimension = build_institution_dimension(
        institution_rows,
        financial_rows,
    )

    validate_financials(financial_rows)
    validate_institutions(institution_dimension)

    write_csv(
        processed_dir / "fact_bank_quarterly.csv",
        FINANCIAL_FIELDS,
        financial_rows,
    )
    write_csv(
        processed_dir / "dim_institution.csv",
        INSTITUTION_STAGING_FIELDS,
        institution_dimension,
    )

    manifest = {
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "date_range": {
            "start": start.isoformat(),
            "end": end.isoformat(),
        },
        "api_base": API_ROOT,
        "source_endpoints": {
            "financials": {
                "filters": filters,
                "fields": list(FINANCIAL_FIELDS),
                **financial_meta,
            },
            "institutions": {
                "filters": "",
                "fields": list(INSTITUTION_FIELDS),
                **institution_meta,
            },
        },
        "financial_certificates_without_reference": len(institution_dimension)
        - len(institution_rows),
        "raw_snapshot_directory": str(raw_dir),
        "staging_files": [
            "processed/fact_bank_quarterly.csv",
            "processed/dim_institution.csv",
        ],
    }
    manifest_path = processed_dir / "extraction_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Prepared {len(financial_rows)} financial rows.")
    print(f"Prepared {len(institution_dimension)} institution rows.")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
