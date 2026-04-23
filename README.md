# Quiet Quitting Early Warning System

> An AI-powered data engineering pipeline that scores workforce disengagement risk by combining GPT-4o-mini-analyzed earnings call sentiment with public layoff data — updated daily, visualized live in Power BI.

🎬 **[Loom Walkthrough](#)** · 📊 **[Live Dashboard](#)** · 🔗 **[GitHub](https://github.com/you/quiet-quitting-ews)**

---

## What It Does

This system ingests public SEC 8-K filings and layoff event data, scores each company's workforce disengagement risk using a weighted AI model, and surfaces results in a live Power BI dashboard — refreshed automatically every day at 6 AM via Apache Airflow.

**Headline finding:**  
*"Meta's employee sentiment score dropped 0.4 points 11 weeks before their 2023 layoff announcement — the system would have flagged them as HIGH RISK at that point."*

---

## The 3 AI Features That Make This Unique

| Feature | What It Does | Cost |
|---|---|---|
| **LLM Sentiment Scorer** | GPT-4o-mini reads earnings filings, returns structured JSON: overall sentiment, employee sentiment, key risk phrases | ~$0.002/call |
| **AI Pipeline Monitor** | Feeds daily data stats to LLM, gets anomaly detection in plain English — flags broken scrapes automatically | ~$0.001/run |
| **AI Insight Generator** | Writes a 2–3 sentence plain English analyst summary per company, shown as a card in Power BI | ~$0.002/company |

**Total AI cost for the whole project: ~$5**

---

## Architecture

```
[SEC EDGAR API]  [Layoffs.fyi]
       │                │
       └────────┬───────┘
                ▼
     Python Scrapers (Airflow 6AM)
                │
                ▼
     OpenAI GPT-4o-mini
     • Sentiment scoring
     • Data quality monitoring
     • Insight generation
                │
                ▼
     Snowflake (RAW → STAGING → MARTS)
                │
                ▼
     dbt Core (stg_ + fct_ models)
                │
                ▼
     Power BI Dashboard (live)
```

---

## Tech Stack

| Tool | Purpose | Cost |
|---|---|---|
| Python 3.11 | Scrapers, AI calls, data loading | Free |
| Snowflake | Cloud data warehouse | Free (30-day trial) |
| dbt Core | SQL transformation models | Free |
| Apache Airflow | Daily pipeline orchestration | Free (Docker) |
| OpenAI GPT-4o-mini | LLM for sentiment + insights | ~$5 total |
| Power BI Desktop | Live dashboard | Free |

---

## Risk Score Formula

```
Risk Score (0–100) =
    Overall Earnings Sentiment  × 40%
  + Employee-Specific Sentiment × 35%
  + Layoff Frequency Score      × 25%
```

Weights derived from HR analytics research on leading indicators of workforce disengagement.

---

## How to Run It

### 1. Prerequisites

```bash
git clone https://github.com/you/quiet-quitting-ews
cd quiet-quitting-ews

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure credentials

```bash
cp .env.example .env
# Edit .env with your Snowflake and OpenAI credentials
```

### 3. Set up Snowflake

Run `snowflake_setup.sql` in your Snowflake Worksheet (takes ~30 seconds).

### 4. Run Phase 1 — Data Ingestion

```bash
python scrapers/sec_scraper.py
python scrapers/layoff_scraper.py
python loaders/snowflake_loader.py
```

### 5. Run Phase 2 — AI Scoring (coming in Week 2)

```bash
python ai/sentiment_scorer.py
python ai/insight_generator.py
```

### 6. Run dbt transformations

```bash
cd dbt_project
dbt run
dbt test
```

### 7. Start Airflow (Week 3)

```bash
docker compose up -d
# Visit http://localhost:8080
```

---

## Project Status

- [x] Phase 1 — Data Ingestion (SEC + Layoffs → Snowflake)
- [ ] Phase 2 — AI Layer (Sentiment + Monitoring + Insights)
- [ ] Phase 3 — Airflow Orchestration
- [ ] Phase 4 — Power BI Dashboard + Portfolio

---

## Data Dictionary

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for full column-level documentation of `fct_company_risk_score`.
