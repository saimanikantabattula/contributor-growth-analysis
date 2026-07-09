"""
run_analysis.py

Pulls monthly_growth_summary from Postgres, saves it as CSV, and produces
two charts:
  1. A stacked bar chart of New / Retained / Resurrected / Churned by month
  2. A Quick Ratio trend line

Usage:
    python src/run_analysis.py --dsn postgresql://user:pass@localhost:5432/growth_db
(or rely on DATABASE_URL in .env, same as load_data.py)
"""

import argparse
import os
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
from sqlalchemy import create_engine
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUTS_DIR = PROJECT_ROOT / "outputs"


def get_engine(dsn: str | None):
    if dsn is None:
        load_dotenv(PROJECT_ROOT / ".env")
        dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise ValueError("No database connection string found. Set DATABASE_URL or pass --dsn.")
    return create_engine(dsn)


def load_summary(engine) -> pd.DataFrame:
    df = pd.read_sql("SELECT * FROM monthly_growth_summary ORDER BY activity_month", engine)
    df["activity_month"] = pd.to_datetime(df["activity_month"])
    return df


def plot_growth_composition(df: pd.DataFrame, out_path: Path):
    fig, ax = plt.subplots(figsize=(11, 6))
    months = df["activity_month"].dt.strftime("%Y-%m")

    ax.bar(months, df["new_users"], label="New", color="#2E86AB")
    ax.bar(months, df["resurrected_users"], bottom=df["new_users"], label="Resurrected", color="#8FBF9F")
    bottom_retained = df["new_users"] + df["resurrected_users"]
    ax.bar(months, df["retained_users"], bottom=bottom_retained, label="Retained", color="#A9C5D9")
    ax.bar(months, -df["churned_users"], label="Churned", color="#D9534F")

    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Monthly Growth Composition: New / Retained / Resurrected vs. Churned")
    ax.set_ylabel("Users")
    ax.set_xlabel("Month")
    plt.xticks(rotation=45, ha="right")
    ax.legend()
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    print(f"  saved {out_path}")


def plot_quick_ratio(df: pd.DataFrame, out_path: Path):
    fig, ax = plt.subplots(figsize=(11, 5))
    months = df["activity_month"].dt.strftime("%Y-%m")

    ax.plot(months, df["quick_ratio"], marker="o", color="#2E86AB", label="Quick Ratio")
    ax.axhline(1, color="#D9534F", linestyle="--", linewidth=1, label="Break-even (Quick Ratio = 1)")

    ax.set_title("Quick Ratio Over Time  =  (New + Resurrected) / Churned")
    ax.set_ylabel("Quick Ratio")
    ax.set_xlabel("Month")
    plt.xticks(rotation=45, ha="right")
    ax.legend()
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    print(f"  saved {out_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dsn", default=None)
    args = parser.parse_args()

    OUTPUTS_DIR.mkdir(exist_ok=True)
    engine = get_engine(args.dsn)

    print("Pulling monthly_growth_summary...")
    df = load_summary(engine)

    csv_out = OUTPUTS_DIR / "monthly_growth_summary.csv"
    df.to_csv(csv_out, index=False)
    print(f"  saved {csv_out}")

    print("Building charts...")
    plot_growth_composition(df, OUTPUTS_DIR / "growth_composition.png")
    plot_quick_ratio(df, OUTPUTS_DIR / "quick_ratio_trend.png")

    print("\nSummary table:")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
