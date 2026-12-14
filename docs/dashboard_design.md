# Report design

The report should stay at the quarterly institution grain. The current scope avoids mixing in branch or annual deposit facts.

## Page 1 — Executive Overview

- KPI cards: assets ($B), deposits ($B), institutions at selected report date, median reported ROA.
- Quarterly line chart: assets and deposits with separate scales or small multiples; never sum balance-sheet stocks across dates.
- YoY growth comparison for assets and deposits.
- Small ranking/concentration callout: top-ten asset share.
- Slicers: report-date range, institution class, state.

## Page 2 — Bank and Peer Performance

- Peer comparison by institution class and state, with current-reference-attribute caveat in a tooltip.
- Scatter plot: assets versus reported ROA; use a logarithmic asset scale if it improves legibility, and expose outliers rather than clipping them.
- Rank table: institution, state/class, assets, deposits, reported ROA, and rank at the selected quarter.
- Cross-filtering among peer visuals; add a drill-through page only after institution-level filtering is confirmed in the native report.

## Page 3 — Trends and Risk Signals

- Quarterly median ROA and NIMY time series, explicitly labeled as medians of bank-reported ratios.
- Count of institutions with negative reported ROA and the selected-period institution count.
- Top-ten asset-share trend and bank ranking for the selected period.
- Tooltips include selected report date, measure units, and source-field definitions.

Use restrained color, readable labels, aligned KPI cards, and no dual axes for unrelated measures. The DAX measure definitions are in `powerbi/measures.dax`; the initial color palette is in `powerbi/theme.json`.
