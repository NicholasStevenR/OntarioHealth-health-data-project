# Project: Provincial Lab Data Quality Analysis — R & Python Validation Scripts

**Prepared by:** Nicholas Steven
**Target Role:** Analyst, Data Analytics (R107512) — Ontario Health
**GitHub Repo:** https://github.com/nicholasstevenr/OntarioHealth-DataAnalytics-project

---

## Problem Statement

Ontario Health's Data Analytics team is responsible for evaluating and advising on quality gaps within Ontario's health system administrative datasets. Lab data feeds from 50+ facilities can contain inconsistent coding, missing fields, outlier values, and linkage errors that, if undetected, will corrupt provincial performance reporting and policy analysis. This project builds an R-based data quality evaluation framework for synthetic OLIS-style laboratory data — matching the statistical validation methods used in Ontario Health's provincial reporting workflow.

---

## Approach

1. Loaded a synthetic Ontario lab dataset (20,000 records) in R, applying tidyverse-based cleaning and validation checks.
2. Conducted statistical quality assessment across five dimensions:
   - **Completeness:** % of required fields populated per facility and test category
   - **Outlier detection:** IQR and Grubbs' test for extreme TAT values by test category
   - **Coding consistency:** Validated test codes against a synthetic OLIS code reference table; flagged unmapped codes
   - **Temporal integrity:** Checked for result timestamps preceding order timestamps; identified late result entry patterns
   - **Linkage quality:** Matched lab records to synthetic patient registry on HCN (Health Card Number); measured match rate and orphaned records
3. Generated a formal data quality scorecard in R (knitr/RMarkdown) with facility-level ratings and remediation recommendations.
4. Exported flagged records as structured CSV for follow-up with data providers — mimicking Ontario Health's data quality feedback process.

---

## Tools Used

- **R (tidyverse, dplyr, ggplot2, knitr):** All validation logic, outlier detection, quality scorecard
- **Python (pandas, sqlite3):** Supplementary cross-validation and export
- **Statistical methods:** IQR outlier detection, Grubbs' test, completeness scoring, match rate analysis
- **OLIS data standards:** Code validation aligned to Ontario Laboratory Information System specifications

---

## Measurable Outcome / Impact

- Completeness analysis identified 3 simulated facilities with >15% missing result timestamps — directly communicated to "data providers" in structured feedback format
- Outlier detection flagged 47 extreme TAT records (>99.5th percentile) not caught by simple range checks — including 3 records that appeared valid but had implausible precision suggesting a system clock error
- Code consistency check: 2.3% of test codes unmapped to OLIS reference — equivalent to ~460 records/year in a 20,000-record dataset that would be excluded from provincial reporting
- RMarkdown scorecard format mirrors the quality reporting templates used in Ontario Health's Data Quality and Operations Management function
