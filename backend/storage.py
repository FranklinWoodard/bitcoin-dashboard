import sqlite3
import time
from pathlib import Path
from typing import List, Dict, Any

DB_PATH = Path(__file__).parent / "data" / "metrics.db"
DB_PATH.parent.mkdir(exist_ok=True)

def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS metrics (
            metric TEXT NOT NULL,
            ts INTEGER NOT NULL,
            value REAL NOT NULL,
            UNIQUE(metric, ts)
        )
    """)
    return conn

def write_point(metric: str, value: float, ts: int | None = None):
    ts = ts or int(time.time())
    with _conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO metrics (metric, ts, value) VALUES (?, ?, ?)",
            (metric, ts, value)
        )

def get_history(metric: str, days: int = 30) -> List[Dict[str, Any]]:
    cutoff = int(time.time()) - days * 86400
    with _conn() as conn:
        rows = conn.execute(
            "SELECT ts, value FROM metrics WHERE metric = ? AND ts >= ? ORDER BY ts ASC",
            (metric, cutoff)
        ).fetchall()
    # Simple downsample to ~180 points
    if len(rows) <= 180:
        return [{"t": r[0], "v": r[1]} for r in rows]
    step = max(1, len(rows) // 180)
    return [{"t": rows[i][0], "v": rows[i][1]} for i in range(0, len(rows), step)][:180]

def prune_old(days: int = 90):
    cutoff = int(time.time()) - days * 86400
    with _conn() as conn:
        conn.execute("DELETE FROM metrics WHERE ts < ?", (cutoff,))
