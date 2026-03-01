# End to End Data Pipeline and Automated Reporting

Pulls financial data from Google Sheets, validates and stores it in Supabase, then generates a fully styled dashboard — back in Google Sheets. No formulas in the output. All logic lives in Python.

---

```Note: All data displayed in this project has been sanitized or randomized for confidentiality purposes. The UI layout and reporting logic remain identical to the production environment.```

## How it works

```
Google Sheets (raw input) → Pydantic validation → Supabase → ETL → Google Sheets (dashboard)
```

Data comes in through Google Sheets, gets validated row-by-row via Pydantic models, and is upserted into Supabase. From there, the reporting scripts pull the clean data, run the numbers, and write everything back to Sheets — styles, layouts, and Plotly charts included — entirely through the API.

---

## Stack

| | |
|---|---|
| Runtime | Python 3.12+ via `uv` |
| Validation | Pydantic V2 |
| Data processing | Polars, Pandas |
| Database | Supabase (PostgreSQL) |
| Charts | Plotly + Kaleido |
| Sheets interface | Google Sheets API v4 |

---

## A few things worth knowing

**Validation before anything touches the DB.** Every row goes through a Pydantic model first. If it doesn't match the schema, it doesn't get written. Keeps the database clean without relying on downstream checks.

**The output sheet has zero formulas.** Totals, breakdowns, percentages — all computed in Python. The sheet is treated as a display layer only, which means nothing breaks if someone accidentally edits a cell.

**Charts are injected.** Plotly renders the charts, they get uploaded, and a formula points to the hosted URL. Avoids the limitations of native Sheets charting.

**Failures are isolated.** If one ingestion source fails, the rest of the pipeline still runs. Same for the reporting modules.

---

## Project structure

```
├── main_ingestion.py       # Runs the full ingestion pipeline (Sheets → Supabase)
├── main_extraction.py      # Pulls processed data into report-ready Sheets
├── main_reporting.py       # Builds and deploys the dashboard (Supabase → Sheets)
├── supabase_upload.py      # Handles upserts with schema/table routing
├── config.py               # Constants, theme tokens, env variable references
├── scripts/
│   ├── models/             # Pydantic models per data source
│   ├── ingestions/         # Per-source fetch and validation logic
│   ├── extractions/        # Extraction scripts per report type
│   └── reporting/          # Modular rendering components (tables, charts, layout)
└── pyproject.toml
```

---

## Setup

**1. Environment variables**

Create a `.env` in the root:

```ini
SUPABASE_URL=your_project_url
SUPABASE_KEY=your_service_role_key
GOOGLE_SHEETS_CREDENTIALS_PATH=path/to/service_account.json
GOOGLE_SHEET_ID=your_spreadsheet_id
```

**2. Install dependencies**

```bash
uv sync
```

**3. Run**

```bash
uv run main_ingestion.py   # Sync raw data to Supabase
uv run main_reporting.py   # Generate the dashboard
```

---

## Sample logs

```
---------------------------------------------------------
STATUS: DATA INGESTION STARTED
---------------------------------------------------------
PROCESS: Chart of Accounts | Success: 142 rows
PROCESS: Expense Ledger    | Success: 856 rows
STATUS: Ingestion Finished in 5.12s
---------------------------------------------------------
REPORT: EXECUTIVE DASHBOARD 2.0
---------------------------------------------------------
STATUS: Rendering Styled Tables... Done.
STATUS: Injecting Plotly Visuals... Done.
STATUS: DEPLOYED in 4.88s
```

---

## Notes

- `supabase_upload.py` routes each dataset to the correct PostgreSQL schema based on the table config in `config.py`. Adding a new source just means adding a new mapping.
- Upserts use `on_conflict` so re-running ingestion is safe — existing records get updated, new ones get appended.
- All timestamps are normalized to `America/Los_Angeles`.

## Sample Dashboard Preview

![Dashboard](dashboard_image/dashboard.png)