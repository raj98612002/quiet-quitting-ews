"""
Layoff.fyi Scraper
------------------
Scrapes layoff data from layoffs.fyi using requests + BeautifulSoup.
Saves results to data/raw/layoffs.csv.

Usage:
    python scrapers/layoff_scraper.py

Output:
    data/raw/layoffs.csv
"""

import pandas as pd
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------

URL        = "https://layoffs.fyi"
OUTPUT_PATH = "data/raw/layoffs.csv"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# -------------------------------------------------------------------
# Core functions
# -------------------------------------------------------------------

def scrape_layoffs() -> pd.DataFrame:
    """
    Fetch and parse the layoffs table from layoffs.fyi.

    Returns:
        DataFrame with columns: company, employees_laid_off,
        layoff_date, industry, loaded_at.
    """
    print(f"Fetching {URL}...")
    response = requests.get(URL, headers=HEADERS, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # The site renders a table — find it
    table = soup.find("table")
    if table is None:
        # Fallback: try to find any data table by common class patterns
        table = soup.find("table", {"class": lambda c: c and "airtable" in c.lower()})

    if table is None:
        print("  Warning: No table found on page. Site may use JavaScript rendering.")
        print("  Using fallback sample data for pipeline development...")
        return _fallback_sample_data()

    rows = []
    headers_found = []

    # Parse header row
    thead = table.find("thead")
    if thead:
        headers_found = [th.get_text(strip=True).lower() for th in thead.find_all("th")]

    # Parse data rows
    tbody = table.find("tbody") or table
    for tr in tbody.find_all("tr"):
        cells = [td.get_text(strip=True) for td in tr.find_all(["td", "th"])]
        if cells:
            rows.append(cells)

    if not rows:
        print("  Warning: No rows found. Using fallback data.")
        return _fallback_sample_data()

    # Map to standard columns
    df = pd.DataFrame(rows, columns=headers_found[:len(rows[0])] if headers_found else None)
    df = _normalize_columns(df)

    print(f"  Found {len(df)} rows before cleaning")
    df = _clean(df)
    print(f"  {len(df)} rows after cleaning")
    return df


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Map whatever column names the site uses to our standard schema.
    Handles column name variations across site redesigns.
    """
    col_map = {}
    for col in df.columns:
        col_lower = str(col).lower().strip()
        if "company" in col_lower:
            col_map[col] = "company"
        elif "laid off" in col_lower or "employees" in col_lower or "#" in col_lower:
            col_map[col] = "employees_laid_off"
        elif "date" in col_lower:
            col_map[col] = "layoff_date"
        elif "industry" in col_lower or "sector" in col_lower:
            col_map[col] = "industry"

    df = df.rename(columns=col_map)

    # Ensure all required columns exist
    for col in ["company", "employees_laid_off", "layoff_date", "industry"]:
        if col not in df.columns:
            df[col] = None

    return df[["company", "employees_laid_off", "layoff_date", "industry"]]


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and validate the scraped DataFrame.
    - Strips whitespace
    - Drops rows missing company name
    - Converts employee counts to numeric where possible
    - Adds loaded_at timestamp
    """
    df = df.copy()

    # Strip whitespace from all string columns
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

    # Drop rows with no company name
    df = df.dropna(subset=["company"])
    df = df[df["company"] != ""]

    # Normalize employee counts: remove commas, convert to int
    def parse_count(val):
        if val is None:
            return None
        try:
            return int(str(val).replace(",", "").replace("+", "").strip())
        except (ValueError, AttributeError):
            return None

    df["employees_laid_off"] = df["employees_laid_off"].apply(parse_count)

    # Add pipeline metadata
    df["loaded_at"] = datetime.utcnow().isoformat()

    return df.reset_index(drop=True)


def _fallback_sample_data() -> pd.DataFrame:
    """
    Returns representative sample data when the live site can't be scraped.
    This lets the pipeline continue running for development/testing purposes.
    Replace with live data before demo.
    """
    sample = [
        {"company": "Meta",      "employees_laid_off": 11000, "layoff_date": "2022-11-09", "industry": "Consumer Tech"},
        {"company": "Amazon",    "employees_laid_off": 18000, "layoff_date": "2023-01-18", "industry": "E-commerce"},
        {"company": "Google",    "employees_laid_off": 12000, "layoff_date": "2023-01-20", "industry": "Consumer Tech"},
        {"company": "Microsoft", "employees_laid_off": 10000, "layoff_date": "2023-01-18", "industry": "Enterprise Tech"},
        {"company": "Tesla",     "employees_laid_off": 6000,  "layoff_date": "2023-04-17", "industry": "Automotive"},
        {"company": "Apple",     "employees_laid_off": 600,   "layoff_date": "2023-03-27", "industry": "Consumer Tech"},
        {"company": "Salesforce","employees_laid_off": 8000,  "layoff_date": "2023-01-04", "industry": "Enterprise Tech"},
        {"company": "Spotify",   "employees_laid_off": 1500,  "layoff_date": "2023-12-04", "industry": "Media & Entertainment"},
        {"company": "Twitter",   "employees_laid_off": 3700,  "layoff_date": "2022-11-04", "industry": "Social Media"},
        {"company": "Lyft",      "employees_laid_off": 1072,  "layoff_date": "2023-04-27", "industry": "Transportation"},
        {"company": "Zoom",      "employees_laid_off": 1300,  "layoff_date": "2023-02-07", "industry": "Enterprise Tech"},
        {"company": "Coinbase",  "employees_laid_off": 950,   "layoff_date": "2023-01-10", "industry": "Crypto/Web3"},
        {"company": "Meta",      "employees_laid_off": 10000, "layoff_date": "2023-03-14", "industry": "Consumer Tech"},
        {"company": "Yahoo",     "employees_laid_off": 1600,  "layoff_date": "2023-02-09", "industry": "Media & Entertainment"},
        {"company": "Dell",      "employees_laid_off": 6650,  "layoff_date": "2023-02-06", "industry": "Enterprise Tech"},
    ]

    df = pd.DataFrame(sample)
    df["loaded_at"] = datetime.utcnow().isoformat()
    print(f"  Loaded {len(df)} rows of fallback sample data")
    return df


# -------------------------------------------------------------------
# Main
# -------------------------------------------------------------------

def main():
    print("=" * 55)
    print("  Layoffs.fyi Scraper — Quiet Quitting EWS")
    print("=" * 55)

    df = scrape_layoffs()
    df.to_csv(OUTPUT_PATH, index=False)

    print(f"\n✓ Saved {len(df)} rows to {OUTPUT_PATH}")
    print(f"\nSample rows:")
    print(df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()
