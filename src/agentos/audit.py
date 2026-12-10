"""SQLite report metadata, excluding payloads and memory."""
import sqlite3
import time
from pathlib import Path
from .runtime import ExecutionReport

class AuditStore:
    def __init__(self, path: str | Path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, status TEXT NOT NULL, created REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS steps(run_id TEXT REFERENCES runs(id), seq INTEGER,
          tool TEXT NOT NULL, status TEXT NOT NULL, elapsed_ms REAL NOT NULL,
          PRIMARY KEY(run_id,seq));
        """)
    def record(self, run_id: str, report: ExecutionReport):
        if not run_id.strip():
            raise ValueError("run ID required")
        with self.db:
            self.db.execute("INSERT INTO runs VALUES (?,?,?)", (run_id,report.status,time.time()))
            self.db.executemany("INSERT INTO steps VALUES (?,?,?,?,?)",
                [(run_id,s.index,s.tool,s.status,s.elapsed_ms) for s in report.steps])
    def read(self, run_id: str):
        row = self.db.execute("SELECT status,created FROM runs WHERE id=?", (run_id,)).fetchone()
        if row is None:
            return None
        steps = self.db.execute("SELECT seq,tool,status,elapsed_ms FROM steps WHERE run_id=? ORDER BY seq", (run_id,)).fetchall()
        return {"status":row[0],"created":row[1],"steps":[dict(zip(("index","tool","status","elapsed_ms"),s)) for s in steps]}
    def close(self):
        self.db.close()
    def __enter__(self):
        return self
    def __exit__(self,*_):
        self.close()
