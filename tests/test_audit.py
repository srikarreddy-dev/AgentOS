import sqlite3
import pytest
from agentos import Action, AgentRuntime, Tool, ToolRegistry
from agentos.audit import AuditStore

def test_persistence_and_payload_exclusion(tmp_path):
    tools = ToolRegistry()
    tools.register(Tool("echo", lambda args, memory: args["secret"]))
    report = AgentRuntime(tools).run([Action("echo", {"secret":"synthetic-private-value"})])
    path = tmp_path/"audit.db"
    with AuditStore(path) as audit:
        audit.record("one",report)
        with pytest.raises(sqlite3.IntegrityError):
            audit.record("one",report)
    with AuditStore(path) as audit:
        row = audit.read("one")
        assert row["status"] == "succeeded"
        assert row["steps"][0]["tool"] == "echo"
        assert audit.read("missing") is None
    assert b"synthetic-private-value" not in path.read_bytes()
