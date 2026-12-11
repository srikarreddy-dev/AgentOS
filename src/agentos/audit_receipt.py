"""Metadata-only execution receipts with independently verifiable fingerprints."""
import hashlib
import json
import re

from .runtime import ExecutionReport

_NAME = re.compile(r"[a-z][a-z0-9_.-]{0,63}")


def _digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _validate_steps(steps, status):
    if status not in ("succeeded", "failed") or len(steps) > 10000:
        raise ValueError("invalid execution receipt")
    for index, row in enumerate(steps, 1):
        if (not isinstance(row, dict) or set(row) != {"index", "tool", "status"}
                or type(row["index"]) is not int or row["index"] != index
                or not isinstance(row["tool"], str) or not _NAME.fullmatch(row["tool"])
                or row["status"] not in ("succeeded", "failed")):
            raise ValueError("invalid step metadata")
        if row["status"] == "failed" and (index != len(steps) or status != "failed"):
            raise ValueError("inconsistent execution status")
    if status == "failed" and (not steps or steps[-1]["status"] != "failed"):
        raise ValueError("missing failed step")


def execution_receipt(report: ExecutionReport, run_id: str):
    """Export only run ID, step order, tool identifiers and status; no payloads."""
    if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", run_id):
        raise ValueError("invalid run ID")
    if len(report.steps) > 10000:
        raise ValueError("too many steps")
    steps = [{"index": step.index, "tool": step.tool, "status": step.status}
             for step in report.steps]
    _validate_steps(steps, report.status)
    previous = _digest({"schema_version": 1, "run_id": run_id})
    chain = []
    for row in steps:
        body = {**row, "previous_sha256": previous}
        previous = _digest(body)
        chain.append({**body, "sha256": previous})
    body = {"schema_version": 1, "run_id": run_id, "status": report.status,
            "steps": chain, "chain_head": previous}
    return {**body, "receipt_sha256": _digest(body)}


def verify_receipt(receipt, expected_sha256):
    """Reject altered, reordered, or truncated receipts using an external anchor."""
    try:
        if not isinstance(receipt, dict) or set(receipt) != {"schema_version", "run_id", "status", "steps",
                            "chain_head", "receipt_sha256"}:
            return False
        if type(receipt["schema_version"]) is not int or receipt["schema_version"] != 1:
            return False
        run_id = receipt["run_id"]
        if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", run_id):
            return False
        chain = receipt["steps"]
        if not isinstance(chain, list) or len(chain) > 10000:
            return False
        previous = _digest({"schema_version": 1, "run_id": run_id})
        steps = []
        for row in chain:
            if not isinstance(row, dict) or set(row) != {"index", "tool", "status", "previous_sha256", "sha256"}:
                return False
            body = {key: value for key, value in row.items() if key != "sha256"}
            if row["previous_sha256"] != previous or row["sha256"] != _digest(body):
                return False
            previous = row["sha256"]
            steps.append({key: row[key] for key in ("index", "tool", "status")})
        _validate_steps(steps, receipt["status"])
        body = {key: value for key, value in receipt.items() if key != "receipt_sha256"}
        return (receipt["chain_head"] == previous
                and receipt["receipt_sha256"] == expected_sha256 == _digest(body))
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError):
        return False
