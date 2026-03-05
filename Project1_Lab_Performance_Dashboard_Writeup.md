# Project: Ontario Provincial Laboratory Performance Dashboard

**Prepared by:** Nicholas Steven
**Target Role:** Analyst, Data Analytics (R107512) — Ontario Health
**GitHub Repo:** https://github.com/nicholasstevenr/OntarioHealth-DataAnalytics-project
**Looker Studio Link:** [Pending publish — Ontario Lab Performance Dashboard]

---

## Problem Statement

Ontario Health oversees a provincial network of 50+ public, hospital, and community laboratories. Decision-makers need ongoing visibility into laboratory performance metrics — turnaround times, test volumes, equipment utilization, and quality indicators — at both the provincial and regional (LHIN/Ontario Health region) level. This project builds the analytical layer and Looker Studio dashboard that translates raw lab data into actionable performance intelligence, mirroring the Data Analytics team's mandate.

---

## Approach

1. Sourced synthetic laboratory performance data modelled on Ontario Health's OLIS (Ontario Laboratories Information System) data structure: test orders, results, timestamps, lab identifiers, and LHIN codes.
2. Computed core performance KPIs using Python (pandas):
   - **Turnaround time (TAT):** Order-to-result time in hours, segmented by test category, priority (stat vs. routine), and lab region
   - **TAT compliance rate:** % of results delivered within MOHLTC benchmark timeframes
   - **Volume by test category and region:** Weekly/monthly trend analysis
   - **Result amendment rate:** % of issued results subsequently amended (quality signal)
3. Aggregated to LHIN/Ontario Health region level for geographic comparison.
4. Built Looker Studio dashboard with:
   - Province-wide TAT heatmap by region
   - Weekly volume trend with seasonal decomposition overlay
   - TAT compliance gauge (% meeting benchmark) per lab and region
   - Top 10 test categories by volume and average TAT
   - Year-over-year comparison controls

---

## Tools Used

- **Python (pandas, numpy):** KPI computation, TAT analysis, LHIN-level aggregation
- **Looker Studio:** Dashboard, heatmaps, trend charts, compliance gauges
- **SQL (SQLite):** Underlying aggregation queries replicating Tableau/Alteryx logic
- **Ontario Health data framework:** KPIs aligned to OLIS reporting standards

---

## Measurable Outcome / Impact

- TAT compliance analysis identified two simulated regions consistently below the 90th percentile benchmark — directly actionable for regional lab managers
- Dashboard replaces a weekly manual Excel summarization process (estimated 5 hours/week)
- Province-wide volume trends surfaced a 23% seasonal spike in respiratory testing (Oct–Nov) consistent with influenza season — supports resource pre-positioning decisions
- Result amendment rate monitoring flagged one simulated lab at 3× the provincial average, triggering a quality investigation pathway
