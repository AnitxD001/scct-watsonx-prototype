"""
db_manager.py
─────────────────────────────────────────────────────────────────────────────
Manages the in-memory SQLite instance that acts as the mock Supply Chain
Control Tower data layer.  

Features: 
- Global nodes (Kolkata, Mumbai, Delhi, Chennai, Cairo, Nairobi).
- Crisis Simulation Engine to test AI mitigation strategies.
─────────────────────────────────────────────────────────────────────────────
"""

import sqlite3
import logging
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd

logger = logging.getLogger("SCCT.DB")

# Module-level singleton connection (one per process)
_conn: Optional[sqlite3.Connection] = None


# ─── Connection ───────────────────────────────────────────────────────────────

def get_connection() -> sqlite3.Connection:
    """Returns the singleton SQLite connection, initialising if needed."""
    global _conn
    if _conn is None:
        initialize_database()
    return _conn


# ─── Initialisation & Seeding ─────────────────────────────────────────────────

def initialize_database() -> sqlite3.Connection:
    """
    Creates all tables and seeds comprehensive mock supply chain data.
    Safe to call multiple times — uses INSERT OR REPLACE.
    """
    global _conn
    _conn = sqlite3.connect(":memory:", check_same_thread=False)
    _conn.row_factory = sqlite3.Row

    cursor = _conn.cursor()

    # ── DDL ────────────────────────────────────────────────────────────────
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS inventory_status (
            sku_id          TEXT    PRIMARY KEY,
            product_name    TEXT    NOT NULL,
            warehouse_loc   TEXT    NOT NULL,
            stock_on_hand   INTEGER NOT NULL,
            safety_stock    INTEGER NOT NULL,
            unit_cost_usd   REAL    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS shipments (
            shipment_id     TEXT    PRIMARY KEY,
            origin          TEXT    NOT NULL,
            destination     TEXT    NOT NULL,
            carrier         TEXT    NOT NULL,
            status          TEXT    NOT NULL,
            eta             TEXT    NOT NULL,
            delay_reason    TEXT
        );

        CREATE TABLE IF NOT EXISTS supplier_risk (
            supplier_id     TEXT    PRIMARY KEY,
            supplier_name   TEXT    NOT NULL,
            risk_score      REAL    NOT NULL,
            lead_time_days  INTEGER NOT NULL,
            status          TEXT    NOT NULL
        );
    """)

    today = datetime.now()

    # ── inventory_status ───────────────────────────────────────────────────
    inventory_data = [
        # ── Kolkata-WH-02 ──────────────────────────────────────────────────
        ("SKU-10024", "Lithium-Ion Battery Pack v4",      "Kolkata-WH-02",  450,  500, 120.50),  # CRITICAL
        ("SKU-10031", "PCB Control Module X200",          "Kolkata-WH-02",  120,  200,  85.00),  # CRITICAL
        ("SKU-10115", "Allen Bradley PLC Module",         "Kolkata-WH-02",   15,   25, 1200.00), # CRITICAL
        ("SKU-10082", "Transformer Core 25kVA",           "Kolkata-WH-02",   95,   50,  650.00), # OK
        ("SKU-10044", "Digital Relay Module DRM-400",     "Kolkata-WH-02",  280,  100,  320.00), # OK

        # ── Mumbai-WH-01 ───────────────────────────────────────────────────
        ("SKU-10045", "Industrial Inverter 5kW",          "Mumbai-WH-01",    80,  150,  340.00), # CRITICAL
        ("SKU-10071", "Solar Panel 400W Monocrystalline", "Mumbai-WH-01",   320,  100,  180.00), # OK
        ("SKU-10126", "Steel Fastener M12 (box of 500)",  "Mumbai-WH-01",  5000,  200,    3.20), # OVERSTOCK
        ("SKU-10058", "Motor Drive VFD 22kW",             "Mumbai-WH-01",   210,  120,  870.00), # OK
        ("SKU-10099", "Switchgear Panel 11kV",            "Mumbai-WH-01",    18,   30, 4500.00), # CRITICAL

        # ── Delhi-WH-03 ────────────────────────────────────────────────────
        ("SKU-10052", "HDPE Pipe 50mm (5m length)",       "Delhi-WH-03",   2200,  500,   12.75), # OVERSTOCK
        ("SKU-10137", "Cable Duct 40x60mm (2m)",          "Delhi-WH-03",   1800,  150,    8.90), # OVERSTOCK
        ("SKU-10091", "Servo Motor 3-Phase 2.2kW",        "Delhi-WH-03",     45,   60,  210.00), # CRITICAL
        ("SKU-10076", "Proximity Sensor Inductive 18mm",  "Delhi-WH-03",    390,  200,   34.00), # OK

        # ── Chennai-WH-04 ──────────────────────────────────────────────────
        ("SKU-10063", "Copper Wire Spool 10AWG (100m)",   "Chennai-WH-04",  980,  300,   45.20), # OK
        ("SKU-10104", "Pressure Sensor 0-10bar",          "Chennai-WH-04",   30,   80,   75.50), # CRITICAL
        ("SKU-10148", "Pneumatic Cylinder 63mm Bore",     "Chennai-WH-04",  560,  200,  125.00), # OK
        ("SKU-10162", "HMI Panel 7-inch Touchscreen",     "Chennai-WH-04",   22,   15,  980.00), # LOW
        
        # ── Cairo-WH-05 (New African Hub) ──────────────────────────────────
        ("SKU-10201", "Cobalt Raw Material (Tons)",       "Cairo-WH-05",   2500, 1000, 4500.00), # OK
        ("SKU-10202", "Copper Cathodes",                  "Cairo-WH-05",    400,  600, 8200.00), # CRITICAL
    ]

    cursor.executemany(
        "INSERT OR REPLACE INTO inventory_status VALUES (?, ?, ?, ?, ?, ?)",
        inventory_data
    )

    # ── shipments ──────────────────────────────────────────────────────────
    shipments_data = [
        ("SH-99211", "Dongguan Battery Mfg", "Kolkata-WH-02",  "DHL Express",       "Delayed",
         (today + timedelta(days=6)).strftime("%Y-%m-%d"),  "Customs Clearance Exception"),

        ("SH-99212", "Rotterdam Port",     "Mumbai-WH-01",   "Maersk Line",        "In Transit",
         (today + timedelta(days=3)).strftime("%Y-%m-%d"),  None),

        ("SH-99213", "Singapore Hub",      "Delhi-WH-03",    "FedEx Freight",      "Delayed",
         (today + timedelta(days=8)).strftime("%Y-%m-%d"),  "Port Congestion - Tuas Terminal"),

        ("SH-99214", "Dubai Jebel Ali",    "Chennai-WH-04",  "Aramex",             "In Transit",
         (today + timedelta(days=2)).strftime("%Y-%m-%d"),  None),

        ("SH-99215", "Guangzhou Factory",  "Kolkata-WH-02",  "Blue Dart Air",      "Processing",
         (today + timedelta(days=12)).strftime("%Y-%m-%d"), None),

        ("SH-99216", "Chennai Port",       "Mumbai-WH-01",   "DTDC Logistics",     "Delivered",
         today.strftime("%Y-%m-%d"),                         None),

        ("SH-99217", "Mumbai JNPT",        "Delhi-WH-03",    "Safexpress",         "Delayed",
         (today + timedelta(days=5)).strftime("%Y-%m-%d"),  "Driver Strike – NH44 Corridor"),

        ("SH-99218", "Bengaluru Depot",    "Kolkata-WH-02",  "Gati KWE",           "In Transit",
         (today + timedelta(days=1)).strftime("%Y-%m-%d"),  None),

        ("SH-99219", "Taipei Factory",     "Chennai-WH-04",  "EVA Air Cargo",      "Delayed",
         (today + timedelta(days=10)).strftime("%Y-%m-%d"), "Typhoon Route Diversion – PAC-N"),

        ("SH-99220", "Frankfurt Hub",      "Mumbai-WH-01",   "Lufthansa Cargo",    "In Transit",
         (today + timedelta(days=4)).strftime("%Y-%m-%d"),  None),

        ("SH-99221", "Kolkata Port",       "Delhi-WH-03",    "TCI Supply Chain",   "In Transit",
         (today + timedelta(days=2)).strftime("%Y-%m-%d"),  None),

        ("SH-99222", "Ho Chi Minh City",   "Mumbai-WH-01",   "Kerry Logistics",    "Delayed",
         (today + timedelta(days=9)).strftime("%Y-%m-%d"),  "Factory Shutdown – Labour Holiday"),
         
        # ── African Routes ─────────────────────────────────────────────────
        ("SH-99301", "Nairobi Minerals Ltd", "Cairo-WH-05",  "Maersk Line",        "In Transit",
         (today + timedelta(days=4)).strftime("%Y-%m-%d"),  None),
         
        ("SH-99302", "Cairo-WH-05",          "Mumbai-WH-01", "Emirates Sky",       "Processing",
         (today + timedelta(days=2)).strftime("%Y-%m-%d"),  None),
    ]

    cursor.executemany(
        "INSERT OR REPLACE INTO shipments VALUES (?, ?, ?, ?, ?, ?, ?)",
        shipments_data
    )

    # ── supplier_risk ──────────────────────────────────────────────────────
    supplier_data = [
        ("SUPP-808", "Apex Logistics & MFG",              42.5, 18,  "Active"),
        ("SUPP-809", "Shenzhen ElectroParts Co.",         71.2, 28,  "High Risk"),
        ("SUPP-810", "TechComponents India Pvt Ltd",       18.4,  7,  "Active"),
        ("SUPP-811", "Osaka Industrial Supply KK",         25.0, 14,  "Active"),
        ("SUPP-812", "Baltic Precision Parts GmbH",        33.8, 21,  "Active"),
        ("SUPP-813", "Gujarat Metals & Alloys Ltd",        55.3, 10,  "Under Review"),
        ("SUPP-814", "Tianjin AutoParts Export Co.",       68.9, 30,  "High Risk"),
        ("SUPP-815", "Precision Drives Chennai Pvt Ltd",   12.1,  5,  "Active"),
        ("SUPP-816", "Hyderabad Circuit Boards Ltd",       29.7,  9,  "Active"),
        ("SUPP-817", "Dongguan Battery Mfg Co.",           80.4, 35,  "Critical Risk"),
        ("SUPP-818", "Seoul Semiconductor Exports",        22.6, 12,  "Active"),
        ("SUPP-819", "Pune Engineering Works",             37.1,  8,  "Active"),
        
        # ── African Suppliers ──────────────────────────────────────────────
        ("SUPP-901", "Nairobi Minerals Ltd",               35.0, 14,  "Active"),
        ("SUPP-902", "Alexandria Logistics Group",         28.5,  8,  "Active"),
    ]

    cursor.executemany(
        "INSERT OR REPLACE INTO supplier_risk VALUES (?, ?, ?, ?, ?)",
        supplier_data
    )

    _conn.commit()
    logger.info("Database initialised — %d SKUs | %d shipments | %d suppliers",
                len(inventory_data), len(shipments_data), len(supplier_data))
    return _conn

# ─── CRISIS SIMULATION ENGINE ─────────────────────────────────────────────────

def trigger_crisis_scenario(scenario: str):
    """
    Mutates the database state to simulate real-world disasters.
    Call this before prompting the AI to test its mitigation capabilities.
    """
    conn = get_connection()
    cursor = conn.cursor()

    if scenario == "supplier_shutdown":
        # Dongguan shuts down operations completely
        cursor.execute("UPDATE supplier_risk SET status = 'OFFLINE - BANKRUPT', risk_score = 100 WHERE supplier_name LIKE '%Dongguan%'")
        cursor.execute("UPDATE shipments SET status = 'Cancelled', delay_reason = 'Supplier Operations Ceased' WHERE origin LIKE '%Dongguan%'")
        logger.warning("CRISIS TRIGGERED: Supplier Shutdown (Dongguan)")

    elif scenario == "warehouse_damage":
        # Mumbai WH takes critical damage
        cursor.execute("UPDATE inventory_status SET stock_on_hand = 0 WHERE warehouse_loc = 'Mumbai-WH-01'")
        cursor.execute("UPDATE shipments SET status = 'Reroute Required', delay_reason = 'Destination Facility Damaged' WHERE destination = 'Mumbai-WH-01'")
        logger.warning("CRISIS TRIGGERED: Warehouse Damage (Mumbai-WH-01)")

    elif scenario == "flu_outbreak":
        # Continental outbreak affecting labor in Africa
        cursor.execute("UPDATE supplier_risk SET lead_time_days = lead_time_days * 3, status = 'Critical Risk' WHERE supplier_name LIKE '%Nairobi%'")
        cursor.execute("UPDATE shipments SET status = 'Delayed', delay_reason = 'Labor Shortage - Biohazard Protocol' WHERE origin LIKE '%Nairobi%' OR origin LIKE '%Cairo%'")
        logger.warning("CRISIS TRIGGERED: Flu Outbreak (Africa)")

    conn.commit()

# ─── Query Execution ──────────────────────────────────────────────────────────

def execute_query(sql: str) -> pd.DataFrame:
    """
    Safely executes a SELECT query against the mock DB.
    Only SELECT statements are permitted (read-only guard).
    """
    clean_sql = sql.strip().rstrip(";")

    if not clean_sql.upper().startswith("SELECT"):
        raise ValueError(f"Only SELECT statements are permitted. Received: {clean_sql[:80]}")

    try:
        df = pd.read_sql_query(clean_sql, get_connection())
        return df
    except Exception as exc:
        logger.error("SQL execution failed: %s | Query: %s", exc, clean_sql[:120])
        raise ValueError(f"SQL execution error: {exc}") from exc


# ─── Schema & Stats (RESTORED) ────────────────────────────────────────────────

def get_schema_info() -> str:
    """Returns a compact schema description for LLM prompts."""
    return """
Tables:
1. inventory_status
   Columns: sku_id (TEXT PK), product_name (TEXT), warehouse_loc (TEXT),
            stock_on_hand (INTEGER), safety_stock (INTEGER), unit_cost_usd (REAL)
   Warehouses: Kolkata-WH-02, Mumbai-WH-01, Delhi-WH-03, Chennai-WH-04, Cairo-WH-05

2. shipments
   Columns: shipment_id (TEXT PK), origin (TEXT), destination (TEXT),
            carrier (TEXT), status (TEXT), eta (TEXT YYYY-MM-DD), delay_reason (TEXT nullable)
   Statuses: 'Delayed', 'In Transit', 'Processing', 'Delivered', 'Cancelled', 'Reroute Required'

3. supplier_risk
   Columns: supplier_id (TEXT PK), supplier_name (TEXT), risk_score (REAL 0-100),
            lead_time_days (INTEGER), status (TEXT)
   Statuses: 'Active', 'High Risk', 'Critical Risk', 'Under Review', 'OFFLINE - BANKRUPT'
"""


def get_dashboard_stats() -> dict:
    """Returns summary statistics for the sidebar dashboard."""
    conn = get_connection()
    stats = {}

    stats["total_skus"]        = pd.read_sql_query("SELECT COUNT(*) AS n FROM inventory_status", conn).iloc[0]["n"]
    stats["critical_stock"]    = pd.read_sql_query("SELECT COUNT(*) AS n FROM inventory_status WHERE stock_on_hand < safety_stock", conn).iloc[0]["n"]
    stats["total_shipments"]   = pd.read_sql_query("SELECT COUNT(*) AS n FROM shipments", conn).iloc[0]["n"]
    stats["delayed_shipments"] = pd.read_sql_query("SELECT COUNT(*) AS n FROM shipments WHERE status IN ('Delayed', 'Cancelled', 'Reroute Required')", conn).iloc[0]["n"]
    stats["total_suppliers"]   = pd.read_sql_query("SELECT COUNT(*) AS n FROM supplier_risk", conn).iloc[0]["n"]
    stats["high_risk_suppliers"] = pd.read_sql_query("SELECT COUNT(*) AS n FROM supplier_risk WHERE risk_score > 60 OR status = 'OFFLINE - BANKRUPT'", conn).iloc[0]["n"]

    return stats


# ── Auto-init on import ────────────────────────────────────────────────────────
initialize_database()