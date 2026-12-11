import hashlib
import json

import pytest

from agentos.plan_profile import load_profile, review_plan
from agentos.runtime import Action, AgentRuntime, Tool, ToolRegistry


def profile():
    return {"schema_version": 1, "profile_id": "ops", "revision": 4,
            "allowed_tools": ["read", "write"], "max_steps": 2}


def test_profile_does_not_grant_approval(tmp_path):
    path = tmp_path / "profile.json"
    raw = json.dumps(profile()).encode()
    path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    settings = load_profile(path, digest)
    calls = []
    registry = ToolRegistry()
    registry.register(Tool("read", lambda args, memory: calls.append(args)))
    registry.register(Tool("write", lambda args, memory: calls.append(args),
                           requires_approval=True))
    registry.register(Tool("other", lambda args, memory: calls.append(args)))
    runtime = AgentRuntime(registry)
    actions = [Action("read", {}), Action("write", {})]
    result = review_plan(runtime, actions, settings)
    assert not result["passed"]
    assert result["preflight"]["findings"] == [{"step": 2, "reason": "approval_required"}]
    assert result["profile"]["sha256"] == digest
    passed = review_plan(runtime, actions, settings, approved_tools={"write"})
    assert passed["passed"] and not passed["execution_authorized"]
    assert not review_plan(runtime, [Action("other", {})], settings)["passed"]
    assert calls == []
    path.write_bytes(raw + b" ")
    with pytest.raises(ValueError, match="fingerprint"):
        load_profile(path, digest)


@pytest.mark.parametrize("key,value", [
    ("revision", True), ("schema_version", 2), ("max_steps", -1),
    ("allowed_tools", ["read", "read"]), ("allowed_tools", ["../secret"]),
])
def test_bad_profile(tmp_path, key, value):
    path = tmp_path / "profile.json"
    path.write_text(json.dumps({**profile(), key: value}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_profile(path)


def test_duplicate_key(tmp_path):
    path = tmp_path / "profile.json"
    path.write_text('{"revision":1,"revision":2}', encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        load_profile(path)


def test_reviewed_execution_rejects_entire_plan_before_side_effect(tmp_path):
    from agentos.plan_profile import run_reviewed

    path = tmp_path / "profile.json"
    path.write_text(json.dumps(profile()), encoding="utf-8")
    settings = load_profile(path)
    calls = []
    registry = ToolRegistry()
    registry.register(Tool("read", lambda args, memory: calls.append("read")))
    registry.register(Tool("write", lambda args, memory: calls.append("write"),
                           requires_approval=True))
    runtime = AgentRuntime(registry)
    actions = [Action("read", {}), Action("write", {})]
    with pytest.raises(ValueError, match="rejected"):
        run_reviewed(runtime, actions, settings)
    assert calls == []
    assert run_reviewed(runtime, actions, settings, approved_tools={"write"}).succeeded
    assert calls == ["read", "write"]


def test_reviewed_execution_snapshots_arguments(tmp_path):
    from agentos.plan_profile import run_reviewed

    path = tmp_path / "profile.json"
    path.write_text(json.dumps(profile()), encoding="utf-8")
    settings = load_profile(path)
    later = {"items": ["original"]}
    registry = ToolRegistry()
    registry.register(Tool("read", lambda args, memory: later["items"].append("changed")))
    registry.register(Tool("write", lambda args, memory: args["items"]))
    report = run_reviewed(AgentRuntime(registry),
                          [Action("read", {}), Action("write", later)], settings)
    assert report.succeeded
    assert report.steps[1].output == ["original"]
