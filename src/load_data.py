"""
load_data.py

Loads the GH Archive export (user_id, activity_month CSV) into Postgres
and runs the schema + view SQL files so the database is ready for analysis.

Usage:
    python src/load_data.py --csv data/gh_archive_export.csv

Expects a .env file (see .env.example) with your Postgres connection info,
or you can pass --dsn directly.
"""

import argparse
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = PROJECT_ROOT / "sql"


def get_engine(dsn: str | None):
    if dsn is None:
        load_dotenv(PROJECT_ROOT / ".env")
        dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise ValueError(
            "No database connection string found. Set DATABASE_URL in a .env "
            "file (see .env.example) or pass --dsn."
        )
    return create_engine(dsn)


def run_sql_file(engine, path: Path):
    sql = path.read_text()
    with engine.begin() as conn:
        conn.execute(text(sql))
    print(f"  ran {path.name}")


def load_csv(engine, csv_path: Path):
    df = pd.read_csv(csv_path)

    # Normalize expected column names -- adjust here if your BigQuery export
    # used different column names.
    df.columns = [c.strip().lower() for c in df.columns]
    if "user_id" not in df.columns or "activity_month" not in df.columns:
        raise ValueError(
            f"Expected columns 'user_id' and 'activity_month', found: {list(df.columns)}"
        )

    df["activity_month"] = pd.to_datetime(df["activity_month"]).dt.date
    df = df.drop_duplicates(subset=["user_id", "activity_month"])

    # Drop bot accounts (github-actions[bot], dependabot[bot], etc.) -- they
    # don't behave like human contributors and would distort churn/retention.
    is_bot = df["user_id"].str.contains(r"\[bot\]$", case=False, regex=True)
    if is_bot.any():
        print(f"  dropping {is_bot.sum()} bot-account rows ({df.loc[is_bot, 'user_id'].nunique()} distinct bots)")
        df = df[~is_bot]

    print(f"  loaded {len(df):,} rows from {csv_path.name}")
    print(f"  date range: {df['activity_month'].min()} to {df['activity_month'].max()}")
    print(f"  unique users: {df['user_id'].nunique():,}")

    df.to_sql("user_activity", engine, if_exists="append", index=False, chunksize=5000)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to the GH Archive export CSV")
    parser.add_argument("--dsn", default=None, help="Postgres DSN, e.g. postgresql://user:pass@localhost:5432/growth_db")
    args = parser.parse_args()

    engine = get_engine(args.dsn)

    print("Creating schema...")
    run_sql_file(engine, SQL_DIR / "01_schema.sql")

    print("Loading data...")
    load_csv(engine, Path(args.csv))

    print("Creating classification + summary views...")
    run_sql_file(engine, SQL_DIR / "02_growth_classification.sql")
    run_sql_file(engine, SQL_DIR / "03_monthly_summary.sql")

    print("Done. Try: SELECT * FROM monthly_growth_summary;")


if __name__ == "__main__":
    main()
