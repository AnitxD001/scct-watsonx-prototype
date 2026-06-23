"""
watsonx_client.py
─────────────────────────────────────────────────────────────────────────────
IBM watsonx.ai client wrapper for the Supply Chain Control Tower.

Two specialised generation functions:
    generate_sql(user_query, schema_info)   →  SQL string
    generate_analysis(user_query, context)  →  Markdown analysis string

Features:
- Uses Meta LLaMA 3 70B Instruct via the EU-DE regional endpoint.
- Fine-tuned Resilience Engineer system prompt for crisis mitigation.
─────────────────────────────────────────────────────────────────────────────
"""

import os
import logging
from functools import lru_cache

from dotenv import load_dotenv
from ibm_watsonx_ai.foundation_models import Model
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

load_dotenv()

logger = logging.getLogger("SCCT.WatsonX")

# ─── Credentials (read from .env) ─────────────────────────────────────────────
WATSONX_API_KEY    = os.getenv("WATSONX_API_KEY",    "")
WATSONX_URL        = os.getenv("WATSONX_URL",        "https://eu-de.ml.cloud.ibm.com")
WATSONX_PROJECT_ID = os.getenv("WATSONX_PROJECT_ID", "")
MODEL_ID           = "meta-llama/llama-3-3-70b-instruct"

_CREDENTIALS = {
    "url":    WATSONX_URL,
    "apikey": WATSONX_API_KEY,
}


# ─── Model Factory ────────────────────────────────────────────────────────────

def _build_model(max_new_tokens: int = 512, temperature: float = 0.0) -> Model:
    """Instantiates the watsonx Model with the given generation parameters."""
    params = {
        GenParams.DECODING_METHOD:  "greedy",
        GenParams.MAX_NEW_TOKENS:   max_new_tokens,
        GenParams.MIN_NEW_TOKENS:   1,
        GenParams.TEMPERATURE:      temperature,
        GenParams.REPETITION_PENALTY: 1.05,
    }

    model = Model(
        model_id=MODEL_ID,
        credentials=_CREDENTIALS,
        params=params,
        project_id=WATSONX_PROJECT_ID,
    )
    logger.debug("watsonx Model instantiated | model=%s | max_tokens=%d | temp=%.2f",
                 MODEL_ID, max_new_tokens, temperature)
    return model


# ─── LLaMA 3 Chat Template Helper ─────────────────────────────────────────────

def _llama3_prompt(system: str, user: str) -> str:
    """Wraps system + user turns in the LLaMA 3 Instruct chat template."""
    return (
        "<|begin_of_text|>"
        "<|start_header_id|>system<|end_header_id|>\n"
        f"{system.strip()}"
        "<|eot_id|>"
        "<|start_header_id|>user<|end_header_id|>\n"
        f"{user.strip()}"
        "<|eot_id|>"
        "<|start_header_id|>assistant<|end_header_id|>\n"
    )


# ─── Archetype A : Text-to-SQL ────────────────────────────────────────────────

_SQL_SYSTEM = """\
You are an expert SQL translator embedded inside a Supply Chain Control Tower.
Your only job is to convert the user's natural-language question into a single,
executable SQLite SELECT query.

Schema:
{schema}

Strict rules:
- Return ONLY the raw SQL query — no markdown fences, no backticks, no explanations.
- Use only the three tables listed in the schema.
- For current date comparisons use: date('now')
- All string comparisons should use LIKE with wildcards where appropriate.
- Always end with a semicolon.
- Never use INSERT, UPDATE, DELETE, or DROP.
STRICT DIALECT RULE: You are querying SQLite3. Do NOT use advanced window functions like PERCENTILE_CONT. If asked for medians or complex aggregations, use basic approximations supported by SQLite."""

def generate_sql(user_query: str, schema_info: str) -> str:
    """
    Calls LLaMA 3 70B to translate a natural-language query into SQLite SQL.
    Returns the raw SQL string (cleaned of any accidental markdown).
    """
    system_prompt = _SQL_SYSTEM.format(schema=schema_info.strip())
    prompt = _llama3_prompt(system_prompt, user_query)

    logger.info("[SQL-GEN] Sending prompt to watsonx...")
    model = _build_model(max_new_tokens=256, temperature=0.0)
    raw = model.generate_text(prompt=prompt)

    # Strip any accidental markdown code fences
    sql = (raw
           .replace("```sql", "")
           .replace("```sqlite", "")
           .replace("```", "")
           .strip())

    logger.info("[SQL-GEN] Generated: %s", sql[:120])
    return sql


# ─── Archetype B : Root-Cause Analysis & Mitigation ──────────────────────────

_ANALYSIS_SYSTEM = """\
You are the SCCT Lead Resilience Engineer for a global Supply Chain Control Tower.
A severe supply chain disruption may have been detected in the operational data.
You have been handed structured operational data extracted from the live database.

Your task:
1. Read the data and the analyst's query carefully to diagnose the failure point.
2. Write a precise, executive-grade Action Plan structured exactly as follows:

**1. CRITICAL EVENT**
(Define the exact failure or disruption based on the data provided)

**2. BLAST RADIUS**
(Bullet list of specific Warehouses, SKUs, and Shipments directly impacted, referencing actual IDs from the data)

**3. IMMEDIATE TACTICAL MITIGATION**
(Specific 24-48 hour intervention: rerouting, inventory transfer, emergency air-freight, or alternative sourcing action)

**4. STRATEGIC LONG-TERM ACTION**
(Specific 30-90 day structural change to prevent recurrence: supplier diversification, safety stock revisions, etc.)

Rules:
- Reference actual IDs and numbers from the data, never invent values.
- Use cold, objective, logistical terminology.
- Do not add any section not listed above."""

def generate_analysis(user_query: str, data_context: str) -> str:
    """
    Calls LLaMA 3 70B to produce a structured risk analysis + mitigation response.
    data_context is a string representation of the SQL query results.
    """
    user_content = (
        f"OPERATIONAL DATA FROM DATABASE:\n"
        f"{'─' * 60}\n"
        f"{data_context}\n"
        f"{'─' * 60}\n\n"
        f"ANALYST QUERY: {user_query}"
    )

    prompt = _llama3_prompt(_ANALYSIS_SYSTEM, user_content)

    logger.info("[ANALYSIS-GEN] Sending prompt to watsonx...")
    # Increased max_new_tokens to 800 to accommodate the in-depth Resilience Engineer output
    model = _build_model(max_new_tokens=800, temperature=0.05)
    response = model.generate_text(prompt=prompt)

    logger.info("[ANALYSIS-GEN] Response length: %d chars", len(response))
    return response.strip()


# ─── Fallback: Pure Consultation (no data) ────────────────────────────────────

_CONSULT_SYSTEM = """\
You are a seasoned Supply Chain Consultant. The user has asked a strategic or
general supply chain question. Provide a structured, practical answer in under
300 words. Use bullet points where appropriate. Be specific and actionable."""

def generate_consultation(user_query: str) -> str:
    """Used when SQL generation fails — provides a direct advisory response."""
    prompt = _llama3_prompt(_CONSULT_SYSTEM, user_query)
    model = _build_model(max_new_tokens=400, temperature=0.1)
    response = model.generate_text(prompt=prompt)
    return response.strip()