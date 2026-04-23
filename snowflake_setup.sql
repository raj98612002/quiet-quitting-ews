-- ================================================================
-- Snowflake Setup SQL — Quiet Quitting EWS
-- Run these statements in the Snowflake UI (Worksheets tab)
-- in order, top to bottom.
-- ================================================================

-- 1. Create the database
CREATE DATABASE IF NOT EXISTS QUIET_QUITTING_DB;
USE DATABASE QUIET_QUITTING_DB;

-- 2. Create schemas (medallion architecture)
CREATE SCHEMA IF NOT EXISTS RAW;       -- raw ingested data
CREATE SCHEMA IF NOT EXISTS STAGING;   -- cleaned/typed dbt models
CREATE SCHEMA IF NOT EXISTS MARTS;     -- final fact tables for Power BI

-- ================================================================
-- RAW SCHEMA TABLES
-- ================================================================

-- SEC earnings filings (8-K) — populated by sec_scraper.py
CREATE TABLE IF NOT EXISTS RAW.raw_sec_filings (
    company             VARCHAR(100)    NOT NULL,
    cik                 VARCHAR(20)     NOT NULL,
    filing_date         DATE,
    accession_number    VARCHAR(50)     NOT NULL,
    raw_text            VARCHAR(16000),  -- first 3000 chars of filing text
    overall_sentiment   FLOAT,          -- filled by Phase 2 AI scorer (-1 to 1)
    employee_sentiment  FLOAT,          -- filled by Phase 2 AI scorer (-1 to 1)
    loaded_at           TIMESTAMP_NTZ   DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (accession_number)
);

-- Layoff events — populated by layoff_scraper.py
CREATE TABLE IF NOT EXISTS RAW.raw_layoffs (
    id                  INTEGER AUTOINCREMENT PRIMARY KEY,
    company             VARCHAR(100)    NOT NULL,
    employees_laid_off  INTEGER,
    layoff_date         DATE,
    industry            VARCHAR(100),
    loaded_at           TIMESTAMP_NTZ   DEFAULT CURRENT_TIMESTAMP()
);

-- ================================================================
-- STAGING SCHEMA TABLES (pre-created for Phase 2 AI layer)
-- ================================================================

-- AI-generated plain English summaries per company
CREATE TABLE IF NOT EXISTS STAGING.company_insights (
    company         VARCHAR(100)    NOT NULL,
    insight_text    VARCHAR(2000),
    generated_at    TIMESTAMP_NTZ   DEFAULT CURRENT_TIMESTAMP()
);

-- ================================================================
-- Quick verification queries — run these to confirm setup
-- ================================================================

-- Should return rows for each object we just created
SHOW TABLES IN DATABASE QUIET_QUITTING_DB;

-- Row count checks (should all be 0 before loading)
SELECT 'raw_sec_filings' AS table_name, COUNT(*) AS row_count FROM RAW.raw_sec_filings
UNION ALL
SELECT 'raw_layoffs',                    COUNT(*) FROM RAW.raw_layoffs
UNION ALL
SELECT 'company_insights',               COUNT(*) FROM STAGING.company_insights;
