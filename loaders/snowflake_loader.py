"""
Snowflake Loader
----------------
Loads SEC filings (JSON) and layoff data (CSV) into Snowflake RAW schema.
Reads credentials from .env — never hardcode secrets.

Usage:
    python loaders/snowflake_loader.py

Prerequisites:
    - Snowflake free trial active
    - QUIET_QUITTING_DB database created
    - RAW schema created
    - raw_sec_filings and raw_layoffs tables created (SQL in snowflake_setup.sql)
"""

import json
import os
import pandas as pd
import snowflake.connector
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------

SNOWFLAKE_CONFIG = {
    "account":   os.getenv("SNOWFLAKE_ACCOUNT"),
    "user":      os.getenv("SNOWFLAKE_USER"),
    "password":  os.getenv("SNOWFLAKE_PASSWORD"),
    "database":  os.getenv("SNOWFLAKE_DATABASE", "QUIET_QUITTING_DB"),
    "schema":    os.getenv("SNOWFLAKE_SCHEMA", "RAW"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
}

SEC_FILINGS_PATH = "data/raw/sec_filings.json"
LAYOFFS_PATH     = "data/raw/layoffs.csv"

# -------------------------------------------------------------------
# Connection
# -------------------------------------------------------------------

def get_connection():
    """
    Create and return a Snowflake connector connection.
    Validates that all required env vars are set before attempting.
    """
    missing = [k for k, v in SNOWFLAKE_CONFIG.items() if not v]
    if missing:
        raise ValueError(
            f"Missing Snowflake credentials in .env: {', '.join(missing)}\n"
            "Copy .env.example → .env and fill in your credentials."
        )

    conn = snowflake.connector.connect(**SNOWFLAKE_CONFIG)
    print(f"✓ Connected to Snowflake account: {SNOWFLAKE_CONFIG['account']}")
    return conn


# -------------------------------------------------------------------
# Loaders
# -------------------------------------------------------------------

def load_sec_filings(conn) -> int:
    """
    Insert or replace SEC filings from data/raw/sec_filings.json
    into RAW.raw_sec_filings.

    Args:
        conn: Active Snowflake connection.

    Returns:
        Number of rows inserted.
    """
    with open(SEC_FILINGS_PATH, "r") as f:
        filings = json.load(f)

    if not filings:
        print("  No SEC filings to load.")
        return 0

    cursor = conn.cursor()

    insert_sql = """
        INSERT INTO RAW.raw_sec_filings
            (company, cik, filing_date, accession_number,
             raw_text, overall_sentiment, employee_sentiment, loaded_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """

    rows = [
        (
            f["company"],
            f["cik"],
            f["filing_date"],
            f["accession_number"],
            f.get("raw_text", ""),
            f.get("overall_sentiment"),
            f.get("employee_sentiment"),
            f.get("loaded_at", datetime.utcnow().isoformat()),
        )
        for f in filings
    ]

    cursor.executemany(insert_sql, rows)
    conn.commit()
    cursor.close()

    print(f"  ✓ Loaded {len(rows)} SEC filings into RAW.raw_sec_filings")
    return len(rows)


def load_layoffs(conn) -> int:
    """
    Insert layoff records from data/raw/layoffs.csv
    into RAW.raw_layoffs.

    Args:
        conn: Active Snowflake connection.

    Returns:
        Number of rows inserted.
    """
    df = pd.read_csv(LAYOFFS_PATH)
    df = df.where(pd.notnull(df), None)  # convert NaN → None for SQL

    cursor = conn.cursor()

    insert_sql = """
        INSERT INTO RAW.raw_layoffs
            (company, employees_laid_off, layoff_date, industry, loaded_at)
        VALUES (%s, %s, %s, %s, %s)
    """

    rows = [
        (
            row["company"],
            row.get("employees_laid_off"),
            row.get("layoff_date"),
            row.get("industry"),
            row.get("loaded_at", datetime.utcnow().isoformat()),
        )
        for _, row in df.iterrows()
    ]

    cursor.executemany(insert_sql, rows)
    conn.commit()
    cursor.close()

    print(f"  ✓ Loaded {len(rows)} layoff rows into RAW.raw_layoffs")
    return len(rows)


def verify_load(conn):
    """
    Run quick row count checks in Snowflake to confirm data landed.
    """
    cursor = conn.cursor()

    for table in ["RAW.raw_sec_filings", "RAW.raw_layoffs"]:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"  ✓ {table}: {count:,} rows")

    cursor.close()


# -------------------------------------------------------------------
# Main
# -------------------------------------------------------------------

def main():
    print("=" * 55)
    print("  Snowflake Loader — Quiet Quitting EWS")
    print("=" * 55)

    conn = get_connection()

    print("\nLoading SEC filings...")
    load_sec_filings(conn)

    print("\nLoading layoff data...")
    load_layoffs(conn)

    print("\nVerifying row counts:")
    verify_load(conn)

    conn.close()
    print("\n✓ All data loaded successfully. Phase 1 complete.")


if __name__ == "__main__":
    main()
