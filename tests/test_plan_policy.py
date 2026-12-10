import pytest

from agentos.plan_policy import inspect_plan


def test_policy():
    assert inspect_plan(["read"], {"read"}, 1)["passed"]
    result = inspect_plan(["read", "write"], {"read"}, 1)
    assert result["violations"] == [{"step": 2, "reason": "not_allowed"},
                                    {"step": 2, "reason": "step_budget"}]
    assert result["execution_authorized"] is False


def test_bad_inputs():
    with pytest.raises(ValueError):
        inspect_plan(["read"], {"read"}, True)
    with pytest.raises(ValueError):
        inspect_plan([""], {"read"}, 1)


def test_registered_preflight_does_not_execute():
    from agentos.runtime import Action, AgentRuntime, Tool, ToolRegistry

    calls = []
    registry = ToolRegistry()
    registry.register(Tool("write", lambda args, memory: calls.append(args),
                           required_arguments=("value",), argument_types={"value": str},
                           requires_approval=True))
    runtime = AgentRuntime(registry, max_steps=1, max_output_bytes=32)
    valid = [Action("write", {"value": "ok"})]
    assert runtime.preflight(valid, approved_tools={"write"})["passed"]
    result = runtime.preflight([Action("write", {"value": 5}), Action("unknown", {})])
    assert {row["reason"] for row in result["findings"]} == {
        "step_budget", "approval_required", "invalid_arguments", "not_registered"
    }
    assert runtime.preflight([Action("write", {"value": "x" * 100})],
                             approved_tools={"write"})["findings"] == [
        {"step": 1, "reason": "input_budget"}
    ]
    assert result["execution_authorized"] is False
    assert calls == []
