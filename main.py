"""
main.py
─────────────────────────────────────────────────────────────────────────────
FastAPI backend for the Supply Chain Control Tower.

Endpoints:
  GET  /health              — liveness check
  POST /chat                — main conversational AI endpoint
  GET  /data/inventory      — full inventory table
  GET  /data/shipments      — full shipments table
  GET  /data/suppliers      — full supplier risk table
  GET  /data/alerts         — all active critical alerts

Run with:
  uvicorn main:app --host 0.0.0.0 --port 8000 --reload
─────────────────────────────────────────────────────────────────────────────
"""

import logging
import os
from datetime import datetime
from typing import Any, Optional

import pandas as pd
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from db_manager import execute_query, get_dashboard_stats
from pipeline import run_pipeline

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s"
)
logger = logging.getLogger("SCCT.API")

# ─── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Supply Chain Control Tower — AI Assistant API",
    description=(
        "Conversational AI for supply chain visibility and risk management. "
        "Powered by IBM watsonx.ai · Meta LLaMA 3 70B Instruct."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Schema Definitions ───────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    query: str
    session_id: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "query": "Which items are below safety stock in Kolkata?",
                "session_id": "sess-001"
            }
        }


class ChatResponse(BaseModel):
    response: str
    sql_query: Optional[str]     = None
    data_table: Optional[list]   = None
    data_summary: Optional[str]  = None
    error: Optional[str]         = None
    mode: Optional[str]          = None
    elapsed_sec: float           = 0.0
    timestamp: str


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/health", tags=["System"])
async def health():
    """Liveness probe — returns system status and model info."""
    return {
        "status":    "operational",
        "model":     "meta-llama/llama-3-3-70b-instruct",
        "region":    "eu-de",
        "timestamp": datetime.now().isoformat(),
        "db_stats":  get_dashboard_stats(),
    }


@app.post("/chat", response_model=ChatResponse, tags=["AI"])
async def chat(request: ChatRequest):
    """
    Main conversational AI endpoint.
    Accepts a natural-language query, runs the full SCCT pipeline,
    and returns structured results including the generated SQL, raw data,
    and an AI-written analysis with mitigation strategies.
    """
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    logger.info("POST /chat | session=%s | query=%r", request.session_id, request.query[:80])
    result = run_pipeline(request.query)
    return ChatResponse(**result)


@app.get("/data/inventory", tags=["Data"])
async def get_inventory():
    """Returns the full inventory_status table sorted by warehouse."""
    df = execute_query(
        "SELECT sku_id, product_name, warehouse_loc, stock_on_hand, "
        "safety_stock, unit_cost_usd FROM inventory_status ORDER BY warehouse_loc, product_name"
    )
    return df.to_dict(orient="records")


@app.get("/data/shipments", tags=["Data"])
async def get_shipments():
    """Returns all shipments, delayed ones first."""
    df = execute_query(
        "SELECT shipment_id, origin, destination, carrier, status, eta, delay_reason "
        "FROM shipments ORDER BY CASE status WHEN 'Delayed' THEN 1 WHEN 'Processing' THEN 2 "
        "WHEN 'In Transit' THEN 3 ELSE 4 END, eta"
    )
    return df.to_dict(orient="records")


@app.get("/data/suppliers", tags=["Data"])
async def get_suppliers():
    """Returns supplier risk profiles sorted by risk score descending."""
    df = execute_query(
        "SELECT supplier_id, supplier_name, risk_score, lead_time_days, status "
        "FROM supplier_risk ORDER BY risk_score DESC"
    )
    return df.to_dict(orient="records")


@app.get("/data/alerts", tags=["Data"])
async def get_alerts():
    """
    Aggregated critical-alerts feed across all three data domains:
    - Inventory below safety stock
    - Delayed shipments
    - High-risk suppliers (score > 60)
    """
    low_stock = execute_query(
        "SELECT 'LOW_STOCK' AS alert_type, "
        "       sku_id      AS id, "
        "       product_name AS name, "
        "       warehouse_loc AS location, "
        "       (stock_on_hand || ' / ' || safety_stock || ' units') AS metric "
        "FROM inventory_status WHERE stock_on_hand < safety_stock"
    )

    delayed = execute_query(
        "SELECT 'DELAYED_SHIPMENT'                          AS alert_type, "
        "       shipment_id                                 AS id, "
        "       (origin || ' → ' || destination)           AS name, "
        "       destination                                 AS location, "
        "       COALESCE(delay_reason, 'Unknown reason')   AS metric "
        "FROM shipments WHERE status = 'Delayed'"
    )

    high_risk = execute_query(
        "SELECT 'HIGH_RISK_SUPPLIER'                         AS alert_type, "
        "       supplier_id                                   AS id, "
        "       supplier_name                                 AS name, "
        "       status                                        AS location, "
        "       ('Risk score: ' || ROUND(risk_score, 1))     AS metric "
        "FROM supplier_risk WHERE risk_score > 60"
    )

    alerts = pd.concat([low_stock, delayed, high_risk], ignore_index=True)
    return alerts.to_dict(orient="records")


# ─── Entrypoint ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", 8000))
    uvicorn.run("main:app", host=host, port=port, reload=True)
