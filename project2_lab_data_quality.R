# Provincial Lab Data Quality Analysis — R Validation Script
# Author: Nicholas Steven
# Target Role: Analyst, Data Analytics (R107512), Ontario Health
# Repo: github.com/nicholasstevenr/OntarioHealth-DataAnalytics-project
#
# Validates synthetic OLIS-style lab data across 5 quality dimensions:
# completeness, outliers, coding, temporal integrity, and linkage.

library(tidyverse)
library(lubridate)
library(scales)

# ── Load data ─────────────────────────────────────────────────────────────────

lab_raw <- read_csv("data/olis_synthetic_lab_data.csv",
                    col_types = cols(
                      order_ts     = col_datetime(),
                      result_ts    = col_datetime(),
                      amendment_ts = col_datetime()
                    ))

code_ref  <- read_csv("data/olis_test_code_reference.csv")   # valid OLIS codes
patient_reg <- read_csv("data/patient_registry_synthetic.csv")  # HCN registry

cat("Records loaded:", nrow(lab_raw), "\n")


# ── 1. COMPLETENESS ───────────────────────────────────────────────────────────

required_cols <- c("order_id", "patient_hcn", "lab_facility_id", "lhin_region",
                   "test_code", "test_category", "priority", "order_ts", "result_ts")

completeness <- lab_raw %>%
  group_by(lab_facility_id) %>%
  summarise(
    total_records = n(),
    across(all_of(required_cols),
           ~ round(mean(!is.na(.)) * 100, 1),
           .names = "pct_complete_{.col}"),
    .groups = "drop"
  ) %>%
  mutate(
    min_completeness = apply(select(., starts_with("pct_complete_")), 1, min),
    completeness_flag = min_completeness < 85
  )

cat("\nFacilities with completeness issues (<85% on any required field):\n")
completeness %>% filter(completeness_flag) %>%
  select(lab_facility_id, min_completeness) %>% print()


# ── 2. OUTLIER DETECTION (TAT) ────────────────────────────────────────────────

tat_df <- lab_raw %>%
  filter(!is.na(order_ts), !is.na(result_ts)) %>%
  mutate(tat_hours = as.numeric(difftime(result_ts, order_ts, units = "hours"))) %>%
  filter(tat_hours >= 0)   # Remove impossible values

# IQR-based outlier detection per test category
tat_outliers <- tat_df %>%
  group_by(test_category, priority) %>%
  mutate(
    q1    = quantile(tat_hours, 0.25),
    q3    = quantile(tat_hours, 0.75),
    iqr   = q3 - q1,
    lower = q1 - 3 * iqr,
    upper = q3 + 3 * iqr,
    is_outlier = tat_hours > upper | tat_hours < lower
  ) %>%
  ungroup()

cat("\nTAT outliers by category:\n")
tat_outliers %>%
  filter(is_outlier) %>%
  count(test_category, priority, name = "outlier_count") %>%
  arrange(desc(outlier_count)) %>%
  print()

# 99.5th percentile extreme cases
extreme_tat <- tat_df %>%
  group_by(test_category) %>%
  filter(tat_hours > quantile(tat_hours, 0.995)) %>%
  ungroup()
cat(sprintf("\nExtreme TAT records (>99.5th pct): %d\n", nrow(extreme_tat)))


# ── 3. CODING CONSISTENCY ─────────────────────────────────────────────────────

code_match <- lab_raw %>%
  left_join(code_ref, by = "test_code") %>%
  summarise(
    total          = n(),
    matched        = sum(!is.na(olis_description)),
    unmatched      = sum(is.na(olis_description)),
    match_rate_pct = round(mean(!is.na(olis_description)) * 100, 2)
  )

cat("\nTest code consistency:\n"); print(code_match)

unmatched_codes <- lab_raw %>%
  anti_join(code_ref, by = "test_code") %>%
  count(test_code, sort = TRUE) %>%
  head(20)

cat("Top unmapped test codes:\n"); print(unmatched_codes)


# ── 4. TEMPORAL INTEGRITY ─────────────────────────────────────────────────────

temporal_errors <- lab_raw %>%
  filter(!is.na(order_ts), !is.na(result_ts)) %>%
  filter(result_ts < order_ts) %>%
  select(order_id, lab_facility_id, order_ts, result_ts)

cat(sprintf("\nTemporal errors (result before order): %d records\n",
            nrow(temporal_errors)))

# Late entry detection (result entered >7 days after collection, routine only)
late_entry <- lab_raw %>%
  filter(!is.na(order_ts), !is.na(result_ts), priority == "ROUTINE") %>%
  mutate(tat_days = as.numeric(difftime(result_ts, order_ts, units = "days"))) %>%
  filter(tat_days > 7) %>%
  count(lab_facility_id, name = "late_entries") %>%
  arrange(desc(late_entries))

cat("Facilities with late result entry (routine TAT > 7 days):\n"); print(late_entry)


# ── 5. LINKAGE QUALITY ────────────────────────────────────────────────────────

linkage <- lab_raw %>%
  left_join(patient_reg %>% select(patient_hcn, registry_match = patient_hcn),
            by = "patient_hcn") %>%
  summarise(
    total_records  = n(),
    matched        = sum(!is.na(registry_match)),
    orphaned       = sum(is.na(registry_match)),
    match_rate_pct = round(mean(!is.na(registry_match)) * 100, 2)
  )

cat("\nPatient registry linkage:\n"); print(linkage)


# ── 6. QUALITY SCORECARD ──────────────────────────────────────────────────────

scorecard <- completeness %>%
  select(lab_facility_id, total_records, min_completeness, completeness_flag) %>%
  left_join(
    tat_outliers %>% filter(is_outlier) %>%
      count(lab_facility_id, name = "tat_outlier_count"),
    by = "lab_facility_id"
  ) %>%
  left_join(
    temporal_errors %>% count(lab_facility_id, name = "temporal_errors"),
    by = "lab_facility_id"
  ) %>%
  replace_na(list(tat_outlier_count = 0, temporal_errors = 0)) %>%
  mutate(
    quality_score = case_when(
      completeness_flag | temporal_errors > 5 ~ "Poor",
      tat_outlier_count > 10                  ~ "Moderate",
      TRUE                                    ~ "Good"
    )
  )

cat("\n── Facility Quality Scorecard ──\n")
print(scorecard %>% arrange(quality_score))

# Export
dir.create("output", showWarnings = FALSE)
write_csv(scorecard,        "output/facility_quality_scorecard.csv")
write_csv(unmatched_codes,  "output/unmapped_test_codes.csv")
write_csv(extreme_tat,      "output/extreme_tat_records.csv")
write_csv(temporal_errors,  "output/temporal_integrity_errors.csv")
cat("\nAll outputs written to output/\n")
