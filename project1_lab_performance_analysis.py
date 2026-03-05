"""
Ontario Provincial Laboratory Performance Analysis
Author: Nicholas Steven
Target Role: Analyst, Data Analytics (R107512), Ontario Health
Repo: github.com/nicholasstevenr/OntarioHealth-DataAnalytics-project

Computes TAT, volume, compliance and quality KPIs from synthetic OLIS-style
lab data, aggregated to LHIN/Ontario Health region level for dashboard export.
"""

import pandas as pd
import numpy as np
from datetime import datetime

# Ontario Health regional benchmarks (TAT hours, illustrative)
TAT_BENCHMARKS = {
    "STAT":         {"chemistry": 1.0, "hematology": 1.0, "microbiology": 4.0, "pathology": 24.0},
    "ROUTINE":      {"chemistry": 4.0, "hematology": 4.0, "microbiology": 48.0, "pathology": 72.0},
}

LHINS = ["Central", "Central East", "Central West", "East", "North East",
         "North West", "South East", "South West", "Toronto Central", "West"]


# ── Load ──────────────────────────────────────────────────────────────────────

def load(path: str) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["order_ts", "result_ts", "amendment_ts"])


# ── Turnaround Time Computation ───────────────────────────────────────────────

def compute_tat(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["tat_hours"] = (
        (df["result_ts"] - df["order_ts"]).dt.total_seconds() / 3600
    ).round(2)
    # Remove negative TAT (data error)
    invalid = df["tat_hours"] < 0
    if invalid.any():
        print(f"Warning: {invalid.sum()} records with negative TAT removed.")
    df = df[~invalid]
    return df


# ── TAT Compliance ────────────────────────────────────────────────────────────

def compute_compliance(df: pd.DataFrame) -> pd.DataFrame:
    def within_benchmark(row):
        priority = row["priority"].upper()
        category = row["test_category"].lower()
        benchmark = TAT_BENCHMARKS.get(priority, {}).get(category)
        if benchmark is None:
            return np.nan
        return int(row["tat_hours"] <= benchmark)

    df["within_benchmark"] = df.apply(within_benchmark, axis=1)
    return df


# ── Regional Aggregation ──────────────────────────────────────────────────────

def regional_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby(["lhin_region", "test_category", "priority"])
        .agg(
            test_volume     = ("order_id", "count"),
            median_tat_hrs  = ("tat_hours", "median"),
            p90_tat_hrs     = ("tat_hours", lambda x: x.quantile(0.90)),
            compliance_rate = ("within_benchmark", "mean"),
        )
        .reset_index()
        .assign(
            median_tat_hrs  = lambda d: d["median_tat_hrs"].round(2),
            p90_tat_hrs     = lambda d: d["p90_tat_hrs"].round(2),
            compliance_rate = lambda d: (d["compliance_rate"] * 100).round(1),
        )
        .sort_values(["lhin_region", "test_category"])
    )


# ── Weekly Volume Trend ───────────────────────────────────────────────────────

def weekly_volume_trend(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["year_week"] = df["order_ts"].dt.to_period("W").dt.start_time
    weekly = (
        df.groupby(["year_week", "test_category"])
        .agg(
            volume        = ("order_id", "count"),
            avg_tat_hours = ("tat_hours", "mean"),
        )
        .reset_index()
    )
    # Add 4-week rolling average per category
    weekly = weekly.sort_values(["test_category", "year_week"])
    weekly["rolling_4w_volume"] = (
        weekly.groupby("test_category")["volume"]
        .transform(lambda x: x.rolling(4, min_periods=1).mean())
        .round(1)
    )
    return weekly


# ── Result Amendment Rate (Quality) ───────────────────────────────────────────

def amendment_rate(df: pd.DataFrame) -> pd.DataFrame:
    amended = (
        df.groupby(["lhin_region", "test_category"])
        .agg(
            total_results   = ("order_id", "count"),
            amended_results = ("amendment_ts", lambda x: x.notna().sum()),
        )
        .reset_index()
    )
    amended["amendment_rate_pct"] = (
        amended["amended_results"] / amended["total_results"] * 100
    ).round(2)
    # Flag labs >2x provincial average
    provincial_avg = amended["amendment_rate_pct"].mean()
    amended["quality_flag"] = amended["amendment_rate_pct"] > provincial_avg * 2
    return amended


# ── Year-over-Year Comparison ──────────────────────────────────────────────────

def yoy_volume(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["year"]  = df["order_ts"].dt.year
    df["month"] = df["order_ts"].dt.month
    monthly = (
        df.groupby(["year", "month", "test_category"])["order_id"].count()
        .reset_index(name="volume")
    )
    prior = monthly.copy()
    prior["year"] += 1
    prior = prior.rename(columns={"volume": "prior_year_volume"})
    merged = monthly.merge(prior[["year","month","test_category","prior_year_volume"]],
                           on=["year","month","test_category"], how="left")
    merged["yoy_change_pct"] = (
        (merged["volume"] - merged["prior_year_volume"])
        / merged["prior_year_volume"].replace(0, np.nan) * 100
    ).round(1)
    return merged


# ── Export ────────────────────────────────────────────────────────────────────

def export_all(results: dict, outdir: str = "output") -> None:
    import os
    os.makedirs(outdir, exist_ok=True)
    for name, df in results.items():
        path = f"{outdir}/{name}.csv"
        df.to_csv(path, index=False)
        print(f"  Exported {len(df)} rows → {path}")


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    df = load("data/olis_synthetic_lab_data.csv")
    df = compute_tat(df)
    df = compute_compliance(df)

    regional    = regional_summary(df)
    weekly      = weekly_volume_trend(df)
    amendments  = amendment_rate(df)
    yoy         = yoy_volume(df)

    print(f"Total records: {len(df):,}")
    print(f"Province-wide TAT compliance: {df['within_benchmark'].mean()*100:.1f}%")
    print(f"Province-wide amendment rate: {(df['amendment_ts'].notna().mean()*100):.2f}%")
    flagged = amendments[amendments["quality_flag"]]
    if not flagged.empty:
        print(f"Quality flags (>2x avg amendment rate): {len(flagged)} lab-category combinations")

    export_all({
        "regional_tat_summary": regional,
        "weekly_volume_trend":  weekly,
        "amendment_rate_quality": amendments,
        "yoy_volume_comparison":  yoy,
    })
