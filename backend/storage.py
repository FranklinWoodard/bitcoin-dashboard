import sqlite3
import time
from contextlib import closing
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
    with closing(_conn()) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO metrics (metric, ts, value) VALUES (?, ?, ?)",
            (metric, ts, value)
        )
        conn.commit()

def get_history(metric: str, days: int = 30) -> List[Dict[str, Any]]:
    days = max(1, min(90, days))
    cutoff = int(time.time()) - days * 86400
    bucket = max(1, (days * 86400) // 180)
    with closing(_conn()) as conn:
        rows = conn.execute(
            """
            SELECT (ts / ?) * ? AS t, AVG(value) AS v
            FROM metrics
            WHERE metric = ? AND ts >= ?
            GROUP BY ts / ?
            ORDER BY t
            """,
            (bucket, bucket, metric, cutoff, bucket)
        ).fetchall()
    return [{"t": int(r[0]), "v": r[1]} for r in rows]

def prune_old(days: int = 90):
    cutoff = int(time.time()) - days * 86400
    with closing(_conn()) as conn:
        conn.execute("DELETE FROM metrics WHERE ts < ?", (cutoff,))
        conn.commit()
