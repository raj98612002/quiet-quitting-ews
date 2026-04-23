"""
SEC EDGAR Scraper
-----------------
Fetches 8-K filings for 5 target companies via the SEC EDGAR public API.
No API key required. User-Agent header is mandatory per SEC policy.

Usage:
    python scrapers/sec_scraper.py

Output:
    data/raw/sec_filings.json
"""

import json
import time
import requests
from datetime import datetime, timezone
from bs4 import BeautifulSoup

# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------

SEC_HEADERS = {
    "User-Agent": "quiet-quitting-ews dev@example.com",
    "Accept-Encoding": "gzip, deflate",
}

COMPANIES = {
    "Apple":     "0000320193",
    "Tesla":     "0001318605",
    "Meta":      "0001326801",
    "Microsoft": "0000789019",
    "Google":    "0001652044",
}

SUBMISSIONS_BASE = "https://data.sec.gov"
ARCHIVES_BASE    = "https://www.sec.gov"
FILING_TYPE      = "8-K"
MAX_FILINGS      = 20
TEXT_TRUNCATE    = 3000
OUTPUT_PATH      = "data/raw/sec_filings.json"

# Filenames to skip when picking the primary filing document
SKIP_FILENAMES = {
    "0", "search.htm", "financial_report.htm", "summary.htm",
    "primary_doc.xml", "index.htm", "index.json",
}


# -------------------------------------------------------------------
# Core functions
# -------------------------------------------------------------------

def get_recent_filings(cik: str, company: str) -> list[dict]:
    """Pull the most recent MAX_FILINGS 8-K submissions for a company."""
    url = f"{SUBMISSIONS_BASE}/submissions/CIK{cik}.json"
    response = requests.get(url, headers=SEC_HEADERS, timeout=15)
    response.raise_for_status()

    data = response.json()
    recent = data.get("filings", {}).get("recent", {})

    forms      = recent.get("form", [])
    dates      = recent.get("filingDate", [])
    accessions = recent.get("accessionNumber", [])
    primary_documents = recent.get("primaryDocument", [])

    filings = []
    for form, date, acc, primary_doc in zip(forms, dates, accessions, primary_documents):
        if form == FILING_TYPE:
            filings.append({
                "company":          company,
                "cik":              cik,
                "form_type":        form,
                "filing_date":      date,
                "accession_number": acc,
                "primary_document": primary_doc,  # comes directly from SEC API
            })
        if len(filings) >= MAX_FILINGS:
            break

    print(f"  [{company}] Found {len(filings)} {FILING_TYPE} filings")
    return filings


def fetch_filing_text(cik: str, accession_number: str, primary_document: str) -> str:
    """
    Download the primary document text for a single filing.
    Uses the primaryDocument name from the SEC submissions API directly —
    no guessing which .htm file is the real filing.
    """
    if not primary_document:
        return ""

    acc_nodash = accession_number.replace("-", "")
    cik_int = int(cik)

    doc_url = (
        f"{ARCHIVES_BASE}/Archives/edgar/data/"
        f"{cik_int}/{acc_nodash}/{primary_document}"
    )

    try:
        doc_response = requests.get(doc_url, headers=SEC_HEADERS, timeout=15)
        doc_response.raise_for_status()

        soup = BeautifulSoup(doc_response.text, "html.parser")
        text = soup.get_text(separator=" ", strip=True)
        return text[:TEXT_TRUNCATE]

    except Exception as e:
        print(f"    Warning: Could not fetch filing text — {e}")
        return ""


def scrape_all_companies() -> list[dict]:
    """Loop through COMPANIES and fetch filings + text for each."""
    all_filings = []

    for company, cik in COMPANIES.items():
        print(f"\nScraping {company} (CIK: {cik})...")

        filings = get_recent_filings(cik, company)

        for i, filing in enumerate(filings, 1):
            acc = filing["accession_number"]
            primary_doc = filing["primary_document"]
            print(f"  Fetching text for filing {i}/{len(filings)}: {acc} → {primary_doc}")

            raw_text = fetch_filing_text(cik, acc, primary_doc)

            all_filings.append({
                "company":           company,
                "cik":               cik,
                "filing_date":       filing["filing_date"],
                "accession_number":  acc,
                "raw_text":          raw_text,
                "overall_sentiment": None,
                "employee_sentiment": None,
                "loaded_at":         datetime.now(timezone.utc).isoformat(),
            })

            time.sleep(0.15)  # rate limit: 10 req/sec max per SEC

    return all_filings


# -------------------------------------------------------------------
# Main
# -------------------------------------------------------------------

def main():
    print("=" * 55)
    print("  SEC EDGAR Scraper — Quiet Quitting EWS")
    print("=" * 55)

    filings = scrape_all_companies()

    with open(OUTPUT_PATH, "w") as f:
        json.dump(filings, f, indent=2)

    print(f"\n✓ Saved {len(filings)} filings to {OUTPUT_PATH}")
    with_text = sum(1 for f in filings if f["raw_text"])
    print(f"✓ {with_text}/{len(filings)} filings have text content")


if __name__ == "__main__":
    main()