import copy
import json

from agentos import Action, AgentRuntime, Tool, ToolRegistry
from agentos.audit_receipt import execution_receipt, verify_receipt


def test_receipt_redacts_and_detects_changes():
    tools = ToolRegistry()
    tools.register(Tool("read", lambda args, memory: "private-output"))

    def fail(args, memory):
        raise ValueError("private-error")

    tools.register(Tool("fail", fail))
    report = AgentRuntime(tools).run([Action("read", {"secret": "private-input"}),
                                      Action("fail", {})])
    receipt = execution_receipt(report, "run-1")
    digest = receipt["receipt_sha256"]
    assert verify_receipt(receipt, digest)
    assert "private-" not in json.dumps(receipt)
    assert receipt == execution_receipt(report, "run-1")
    changed = copy.deepcopy(receipt)
    changed["steps"].reverse()
    assert not verify_receipt(changed, digest)
    changed = copy.deepcopy(receipt)
    changed["steps"].pop()
    assert not verify_receipt(changed, digest)
    changed = copy.deepcopy(receipt)
    changed["status"] = "succeeded"
    assert not verify_receipt(changed, digest)
    assert not verify_receipt(receipt, "0" * 64)


def test_empty_execution_receipt():
    receipt = execution_receipt(AgentRuntime(ToolRegistry()).run([]), "empty")
    assert verify_receipt(receipt, receipt["receipt_sha256"])


def test_malformed_receipts_fail_closed():
    assert not verify_receipt(None, "0" * 64)
    assert not verify_receipt([], "0" * 64)
    receipt = execution_receipt(AgentRuntime(ToolRegistry()).run([]), "empty")
    receipt["steps"] = [None]
    assert not verify_receipt(receipt, receipt["receipt_sha256"])
