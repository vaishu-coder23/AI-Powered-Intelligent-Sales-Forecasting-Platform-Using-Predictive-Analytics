import os, sqlite3
from pathlib import Path

DB_PATH = os.getenv("DATABASE_PATH", "./data/salesgenie.db")
Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 company_name TEXT NOT NULL,
 industry TEXT NOT NULL DEFAULT 'Unknown',
 contact_name TEXT NOT NULL DEFAULT 'there',
 contact_title TEXT NOT NULL DEFAULT '',
 email TEXT, phone TEXT,
 company_size INTEGER NOT NULL DEFAULT 0,
 annual_revenue REAL NOT NULL DEFAULT 0,
 engagement_score REAL NOT NULL DEFAULT 0,
 website_visits INTEGER NOT NULL DEFAULT 0,
 email_opens INTEGER NOT NULL DEFAULT 0,
 email_clicks INTEGER NOT NULL DEFAULT 0,
 budget_confirmed INTEGER NOT NULL DEFAULT 0,
 need_identified INTEGER NOT NULL DEFAULT 0,
 decision_maker INTEGER NOT NULL DEFAULT 0,
 lead_status TEXT NOT NULL DEFAULT 'New',
 notes TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crm_sync_logs (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 lead_id INTEGER NOT NULL,
 provider TEXT NOT NULL,
 sync_type TEXT NOT NULL DEFAULT 'contact',
 status TEXT NOT NULL DEFAULT 'dry_run',
 remote_id TEXT,
 payload TEXT,
 message TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(lead_id) REFERENCES leads(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sales_interactions (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 lead_id INTEGER NOT NULL,
 interaction_type TEXT NOT NULL DEFAULT 'Call',
 title TEXT NOT NULL,
 raw_transcript TEXT NOT NULL,
 executive_summary TEXT NOT NULL,
 key_discussion_points TEXT NOT NULL,
 action_items TEXT NOT NULL,
 sentiment TEXT NOT NULL DEFAULT 'Positive',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(lead_id) REFERENCES leads(id) ON DELETE CASCADE
);
"""

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with connect() as conn:
        conn.executescript(SCHEMA)

BOOL_FIELDS = {"budget_confirmed", "need_identified", "decision_maker"}
def row_to_dict(row):
    if row is None: return None
    result = dict(row)
    for field in BOOL_FIELDS:
        result[field] = bool(result[field])
    return result
