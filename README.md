# 🔭 Supply Chain Control Tower — Conversational AI Prototype

**IBM watsonx.ai · Meta LLaMA 3 70B Instruct · FastAPI · Streamlit · SQLite**

A functional prototype of an AI-powered Supply Chain Control Tower (SCCT) that allows logistics managers, inventory analysts, and procurement officers to query supply chain state, predict disruptions, and generate mitigation strategies via natural language.

---

## Project Structure

```
scct/
├── .streamlit/
│   └── config.toml          # Dark ops-room Streamlit theme
├── .env                     # API credentials (never commit this)
├── requirements.txt
│
├── db_manager.py            # SQLite mock data layer (inventory, shipments, suppliers)
├── watsonx_client.py        # IBM watsonx.ai model client — SQL generation + analysis
├── pipeline.py              # Orchestrates the full query → SQL → analysis pipeline
│
├── main.py                  # FastAPI REST API  (port 8000)
└── streamlit_app.py         # Streamlit Control Tower UI  (port 8501)
```

---

## Setup

### 1. Create and activate virtual environment

```bash
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Verify `.env` credentials

```
WATSONX_API_KEY=<your_key>
WATSONX_URL=https://eu-de.ml.cloud.ibm.com
WATSONX_PROJECT_ID=<your_project_id>
```

---

## Running the Application

### Option A — Streamlit UI only (recommended for demos)

```bash
streamlit run streamlit_app.py
```

Opens at **http://localhost:8501**

The Streamlit app runs the full pipeline in-process — no second terminal needed.

---

### Option B — FastAPI + Streamlit (production-style)

**Terminal 1 — API server:**
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

API docs: **http://localhost:8000/docs**

**Terminal 2 — Streamlit UI:**
```bash
streamlit run streamlit_app.py
```

---

## How It Works

### Pipeline Flow

```
User Query (natural language)
       │
       ▼
┌─────────────────────────────────┐
│  Stage 1: Text-to-SQL           │  LLaMA 3 70B converts query to
│  (LLaMA 3 70B via watsonx)      │  executable SQLite SELECT statement
└─────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│  Stage 2: SQL Execution         │  Query runs against in-memory
│  (SQLite mock DB)               │  mock supply chain database
└─────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│  Stage 3: Risk Analysis         │  LLaMA 3 70B synthesises data
│  (LLaMA 3 70B via watsonx)      │  into structured analysis +
└─────────────────────────────────┘  2 mitigation pathways
       │
       ▼
  Structured Response
  { response, sql_query, data_table, data_summary, elapsed_sec }
```

### Mock Database

Three tables seeded with realistic data:

| Table | Records | Description |
|---|---|---|
| `inventory_status` | 18 SKUs | Stock levels across KOL, MUM, DEL, CHN warehouses |
| `shipments` | 12 shipments | Transit status, ETAs, delay reasons |
| `supplier_risk` | 12 suppliers | Risk scores, lead times, operational status |

---

## Sample Queries to Try

```
Which items are below safety stock in Kolkata?
Show all delayed shipments and their root causes
List suppliers with risk score above 60
What is the current battery pack supply risk and how do we resolve it?
Which warehouse has the highest number of critical stockouts?
Show shipments arriving in the next 3 days
What are the highest unit cost items currently below safety threshold?
Analyze the total supply chain risk and recommend strategic actions
```

---

## API Endpoints (FastAPI)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | System status + DB stats |
| POST | `/chat` | Main conversational AI endpoint |
| GET | `/data/inventory` | Full inventory table |
| GET | `/data/shipments` | All shipments |
| GET | `/data/suppliers` | Supplier risk profiles |
| GET | `/data/alerts` | Consolidated critical alerts |

**POST `/chat` request body:**
```json
{
  "query": "Which items are below safety stock in Kolkata?",
  "session_id": "optional-session-id"
}
```

---

## Architecture Notes

- **LLM Model**: `meta-llama/llama-3-70b-instruct` via IBM watsonx.ai EU-DE
- **Decoding**: Greedy (deterministic) for SQL generation; temperature 0.05 for analysis
- **Database**: In-memory SQLite (reinitialises on startup — data is seeded fresh each run)
- **Guard**: SQL executor rejects any non-SELECT statements
- **Fallback**: If SQL generation fails, pipeline falls back to a direct consultation mode so the UI always returns a useful response

---

## Changing the Model

If `meta-llama/llama-3-70b-instruct` is unavailable in your region, edit `MODEL_ID` in `watsonx_client.py`:

```python
# Alternatives available on watsonx.ai:
MODEL_ID = "ibm/granite-13b-instruct-v2"
MODEL_ID = "meta-llama/llama-3-8b-instruct"
MODEL_ID = "mistralai/mistral-large"
```

---

*Built for IBM Consulting Supply Chain AI Internship prototype · Powered by IBM watsonx.ai. made by Anitketan Suin*
