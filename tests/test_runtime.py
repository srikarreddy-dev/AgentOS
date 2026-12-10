import pytest

from agentos import Action, AgentRuntime, Memory, Tool, ToolRegistry
from agentos.runtime import AgentError


def registry():
    tools = ToolRegistry()
    tools.register(Tool("add", lambda args, memory: args["a"] + args["b"]))
    tools.register(Tool("save", lambda args, memory: memory.remember(args["key"], args["value"]) or True))
    return tools


def test_allowlisted_tool_execution_and_trace():
    report = AgentRuntime(registry()).run([Action("add", {"a": 2, "b": 3})])
    assert report.succeeded
    assert report.steps[0].output == 5
    assert report.steps[0].status == "succeeded"
    assert report.steps[0].elapsed_ms >= 0


def test_unknown_tool_is_rejected():
    with pytest.raises(AgentError, match="not allowlisted"):
        AgentRuntime(registry()).run([Action("shell", {})])


def test_plan_step_budget_is_enforced_before_execution():
    calls = []
    tools = ToolRegistry()
    tools.register(Tool("touch", lambda args, memory: calls.append(1)))
    with pytest.raises(AgentError, match="step budget"):
        AgentRuntime(tools, max_steps=1).run([Action("touch", {}), Action("touch", {})])
    assert calls == []


def test_tool_error_stops_the_plan_and_is_recorded():
    tools = ToolRegistry()
    tools.register(Tool("fail", lambda args, memory: 1 / 0))
    tools.register(Tool("later", lambda args, memory: "should not run"))
    report = AgentRuntime(tools).run([Action("fail", {}), Action("later", {})])
    assert report.status == "failed"
    assert len(report.steps) == 1
    assert "ZeroDivisionError" in report.steps[0].error


def test_input_and_output_budgets():
    tools = ToolRegistry()
    tools.register(Tool("echo", lambda args, memory: args))
    runtime = AgentRuntime(tools, max_output_bytes=8)
    report = runtime.run([Action("echo", {"value": "this is too large"})])
    assert report.status == "failed"
    assert "input exceeds" in report.steps[0].error


def test_memory_is_bounded_and_json_safe():
    memory = Memory(max_items=2)
    memory.remember("a", 1)
    memory.remember("b", 2)
    memory.remember("c", 3)
    assert memory.recall("a") is None
    assert memory.snapshot() == {"b": 2, "c": 3}
    with pytest.raises(ValueError):
        memory.remember("bad", float("nan"))


def test_duplicate_tool_registration_is_rejected():
    tools = registry()
    with pytest.raises(AgentError, match="already registered"):
        tools.register(Tool("add", lambda args, memory: None))
