"""
pipeline.py
─────────────────────────────────────────────────────────────────────────────
Orchestrates the full SCCT query lifecycle:

  User Query
      │
      ▼
  Text-to-SQL  (LLaMA 3 via watsonx)
      │
      ▼
  SQL Executor  (SQLite mock data layer)
      │
      ▼
  Risk Analyst  (LLaMA 3 via watsonx)
      │
      ▼
  Structured Response  → { response, sql_query, data_table, data_summary, ... }

On SQL failure, falls back to a direct consultation mode so the UI always
receives a useful answer.
─────────────────────────────────────────────────────────────────────────────
"""

import logging
import time
from datetime import datetime
from typing import Any

from db_manager import execute_query, get_schema_info
from watsonx_client import generate_sql, generate_analysis, generate_consultation

logger = logging.getLogger("SCCT.Pipeline")

# ─── Pipeline Response Type ───────────────────────────────────────────────────

def _empty_result() -> dict[str, Any]:
    return {
        "response":     "",
        "sql_query":    None,
        "data_table":   None,    # list[dict] or None
        "data_summary": None,    # "N records retrieved" or None
        "error":        None,
        "mode":         None,    # "full" | "consultation"
        "elapsed_sec":  0.0,
        "timestamp":    datetime.now().isoformat(),
    }


# ─── Main Pipeline ────────────────────────────────────────────────────────────

def run_pipeline(user_query: str) -> dict[str, Any]:
    """
    Full two-stage pipeline: SQL generation + risk analysis.

    Returns a dict that can be serialised to JSON or consumed directly by
    the Streamlit UI.
    """
    result = _empty_result()
    result["timestamp"] = datetime.now().isoformat()
    t0 = time.perf_counter()

    logger.info("═══ Pipeline START ═══ query=%r", user_query[:100])

    try:
        schema_info = get_schema_info()

        # ── Stage 1: Text-to-SQL ───────────────────────────────────────────
        logger.info("Stage 1 | Text-to-SQL generation")
        sql_raw = generate_sql(user_query, schema_info)

        # Defensive clean: strip fences or stray whitespace
        sql_clean = (sql_raw
                     .replace("```sql", "").replace("```sqlite", "").replace("```", "")
                     .strip().rstrip(";"))
        result["sql_query"] = sql_clean + ";"

        # ── Stage 2: Execute SQL ───────────────────────────────────────────
        logger.info("Stage 2 | Executing SQL: %s", sql_clean[:100])
        df = execute_query(sql_clean)

        if df.empty:
            data_context = "Query executed successfully but returned 0 rows."
            result["data_table"]   = []
            result["data_summary"] = "0 records found"
        else:
            result["data_table"]   = df.to_dict(orient="records")
            result["data_summary"] = f"{len(df)} record{'s' if len(df) != 1 else ''} retrieved"
            # Build readable table string for LLM context (max 25 rows)
            data_context = df.head(25).to_string(index=False)

        logger.info("Stage 2 | %s", result["data_summary"])

        # ── Stage 3: Risk Analysis ─────────────────────────────────────────
        logger.info("Stage 3 | Generating risk analysis + mitigation")
        analysis = generate_analysis(user_query, data_context)
        result["response"] = analysis
        result["mode"]     = "full"

    except ValueError as ve:
        # SQL execution error — try consultation fallback
        logger.warning("SQL execution failed: %s — falling back to consultation", ve)
        result["error"]     = str(ve)
        result["sql_query"] = result.get("sql_query") or f"[Generation failed: {ve}]"
        try:
            result["response"] = generate_consultation(user_query)
            result["mode"]     = "consultation"
        except Exception as fe:
            result["response"] = (
                "I was unable to process your query against the database, "
                f"and the fallback also encountered an error: {fe}. "
                "Please rephrase your question or check system logs."
            )
            result["mode"] = "error"

    except Exception as exc:
        # Unexpected error — still try to give a useful response
        logger.error("Unexpected pipeline error: %s", exc, exc_info=True)
        result["error"] = str(exc)
        try:
            result["response"] = generate_consultation(user_query)
            result["mode"]     = "consultation"
        except Exception:
            result["response"] = f"An unexpected system error occurred: {exc}"
            result["mode"]     = "error"

    result["elapsed_sec"] = round(time.perf_counter() - t0, 2)
    logger.info("═══ Pipeline END ═══ mode=%s | elapsed=%.2fs",
                result["mode"], result["elapsed_sec"])
    return result
