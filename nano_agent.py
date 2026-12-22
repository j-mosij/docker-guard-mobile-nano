#!/usr/bin/env python3
"""Nano Node Agent — online RPC sync + offline queue (stdlib only).

WARNING: Never pass private keys or seed phrases through this agent,
AI CLI sandboxes, or the HTTP proxy. Keep signing on a dedicated
offline/hardware-backed step.
"""
import json, os, sqlite3, time, urllib.request, urllib.error
from pathlib import Path

DB_PATH = Path(os.environ.get("NANO_AGENT_DB", "./nano_agent.sqlite"))
RPC_URL = os.environ.get("NANO_RPC_URL", "http://127.0.0.1:7076")
OFFLINE_MODE = os.environ.get("NANO_OFFLINE", "0") == "1"

def init_db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            payload TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at REAL NOT NULL
        )
    """)
    con.commit()
    return con

def rpc_call(payload: dict, timeout: float = 4.0) -> dict:
    req = urllib.request.Request(
        RPC_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

def enqueue(con, action: str, payload: dict):
    con.execute(
        "INSERT INTO queue (action, payload, status, created_at) VALUES (?, ?, 'pending', ?)",
        (action, json.dumps(payload), time.time()),
    )
    con.commit()

def sync_once(con):
    if OFFLINE_MODE:
        return {"online": False, "flushed": 0}
    try:
        version = rpc_call({"action": "version"})
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        return {"online": False, "error": str(e), "flushed": 0}

    rows = con.execute("SELECT id, action, payload FROM queue WHERE status = 'pending' ORDER BY id").fetchall()
    flushed = 0
    for row_id, action, raw_payload in rows:
        data = json.loads(raw_payload)
        data["action"] = action
        rpc_call(data)
        con.execute("UPDATE queue SET status = 'sent' WHERE id = ?", (row_id,))
        flushed += 1
    con.commit()
    return {"online": True, "node_vendor": version.get("node_vendor"), "flushed": flushed}

if __name__ == "__main__":
    con = init_db()
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "queue-account":
        enqueue(con, "account_info", {"account": sys.argv[2], "representative": True})
        print("Queued.")
    elif cmd == "sync":
        print(json.dumps(sync_once(con), indent=2))
    else:
        pending = con.execute("SELECT COUNT(*) FROM queue WHERE status = 'pending'").fetchone()[0]
        print(json.dumps({"db": str(DB_PATH), "offline": OFFLINE_MODE, "pending": pending}, indent=2))
