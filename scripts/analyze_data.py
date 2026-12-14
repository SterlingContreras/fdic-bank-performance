#!/usr/bin/env python3
"""Summarize validated FDIC quarterly trends without treating balances as flows."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import median


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def amount(row: dict[str, str], field: str) -> Decimal | None:
    value = row.get(field, "")
    return Decimal(value) if value else None


def prior_quarter_end(report_date: date) -> date:
    current_quarter_start_month = ((report_date.month - 1) // 3) * 3 + 1
    return date(report_date.year, current_quarter_start_month, 1) - timedelta(days=1)


def pct_change(current: Decimal, previous: Decimal | None) -> float | None:
    if previous is None or previous == 0:
        return None
    return float((current / previous - 1) * 100)


def analyze(facts: list[dict[str, str]]) -> tuple[list[dict], dict]:
    grouped: dict[date, list[dict[str, str]]] = defaultdict(list)
    income_ytd: dict[tuple[str, date], Decimal | None] = {}
    parsed = []
    for row in facts:
        report_date = datetime.strptime(row["REPDTE"], "%Y%m%d").date()
        parsed.append((report_date, row))
        grouped[report_date].append(row)
        income_ytd[(row["CERT"], report_date)] = amount(row, "NETINC")

    quarterly_metrics = []
    for report_date in sorted(grouped):
        rows = grouped[report_date]
        assets = [amount(row, "ASSET") for row in rows]
        deposits = [amount(row, "DEP") for row in rows]
        roa = [amount(row, "ROA") for row in rows]
        nim = [amount(row, "NIMY") for row in rows]
        asset_total = sum((value for value in assets if value is not None), Decimal(0))
        deposit_total = sum((value for value in deposits if value is not None), Decimal(0))
        bank_assets = sorted(
            (value for value in assets if value is not None),
            reverse=True,
        )
        top_ten_share = (
            float(sum(bank_assets[:10], Decimal(0)) / asset_total * 100)
            if asset_total
            else None
        )
        valid_roa = [value for value in roa if value is not None]
        valid_nim = [value for value in nim if value is not None]

        quarterly_net_income = Decimal(0)
        net_income_rows = 0
        for row in rows:
            current_ytd = income_ytd[(row["CERT"], report_date)]
            if current_ytd is None:
                continue
            quarter_number = (report_date.month - 1) // 3 + 1
            if quarter_number == 1:
                quarterly_net_income += current_ytd
                net_income_rows += 1
                continue
            prior_date = prior_quarter_end(report_date)
            previous_ytd = income_ytd.get((row["CERT"], prior_date))
            if previous_ytd is not None:
                quarterly_net_income += current_ytd - previous_ytd
                net_income_rows += 1

        quarterly_metrics.append(
            {
                "report_date": report_date.isoformat(),
                "year": report_date.year,
                "quarter": (report_date.month - 1) // 3 + 1,
                "institution_count": len(rows),
                "assets_source_thousands": str(asset_total),
                "deposits_source_thousands": str(deposit_total),
                "assets_billions_usd": float(asset_total / Decimal(1_000_000)),
                "deposits_billions_usd": float(deposit_total / Decimal(1_000_000)),
                "top_10_asset_share_pct": top_ten_share,
                "median_reported_roa_pct_points": (
                    float(median(valid_roa)) if valid_roa else None
                ),
                "median_reported_nimy_pct_points": (
                    float(median(valid_nim)) if valid_nim else None
                ),
                "net_income_quarter_source_thousands": str(quarterly_net_income),
                "net_income_quarter_reporting_banks": net_income_rows,
            }
        )

    metrics_by_date = {
        row["report_date"]: row for row in quarterly_metrics
    }
    for row in quarterly_metrics:
        report_date = date.fromisoformat(row["report_date"])
        prior_year_date = date(
            report_date.year - 1,
            report_date.month,
            report_date.day,
        )
        previous = metrics_by_date.get(prior_year_date.isoformat())
        if previous is None:
            row["assets_yoy_change_pct"] = None
            row["deposits_yoy_change_pct"] = None
            row["institution_count_yoy_change_pct"] = None
        else:
            row["assets_yoy_change_pct"] = pct_change(
                Decimal(row["assets_source_thousands"]),
                Decimal(previous["assets_source_thousands"]),
            )
            row["deposits_yoy_change_pct"] = pct_change(
                Decimal(row["deposits_source_thousands"]),
                Decimal(previous["deposits_source_thousands"]),
            )
            row["institution_count_yoy_change_pct"] = pct_change(
                Decimal(row["institution_count"]),
                Decimal(previous["institution_count"]),
            )

    latest = quarterly_metrics[-1]
    earliest = quarterly_metrics[0]
    summary = {
        "report_date_count": len(quarterly_metrics),
        "first_quarter": earliest,
        "latest_quarter": latest,
        "first_to_latest": {
            "institution_count_change": latest["institution_count"]
            - earliest["institution_count"],
            "institution_count_change_pct": pct_change(
                Decimal(latest["institution_count"]),
                Decimal(earliest["institution_count"]),
            ),
            "assets_change_pct": pct_change(
                Decimal(latest["assets_source_thousands"]),
                Decimal(earliest["assets_source_thousands"]),
            ),
            "deposits_change_pct": pct_change(
                Decimal(latest["deposits_source_thousands"]),
                Decimal(earliest["deposits_source_thousands"]),
            ),
            "top_10_asset_share_change_percentage_points": (
                latest["top_10_asset_share_pct"]
                - earliest["top_10_asset_share_pct"]
            ),
        },
        "highest_asset_quarter": max(
            quarterly_metrics,
            key=lambda row: Decimal(row["assets_source_thousands"]),
        ),
        "highest_deposit_quarter": max(
            quarterly_metrics,
            key=lambda row: Decimal(row["deposits_source_thousands"]),
        ),
        "income_quarter_coverage_note": (
            "Quarter income is derived from NETINC year-to-date values; "
            "a bank is included only when the current value and immediately "
            "preceding quarter value are both present."
        ),
    }
    return quarterly_metrics, summary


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
    quarterly_metrics, summary = analyze(facts)

    columns = list(quarterly_metrics[0])
    with (processed / "quarterly_metrics.csv").open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(quarterly_metrics)
    report_path = processed / "trend_summary.json"
    report_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"Quarterly metrics: {processed / 'quarterly_metrics.csv'}")
    print(f"Trend summary: {report_path}")


if __name__ == "__main__":
    main()
