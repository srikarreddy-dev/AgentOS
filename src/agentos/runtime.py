"""A deterministic and auditable executor for explicitly supplied agent actions."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from time import monotonic
from types import MappingProxyType
from typing import Any, Callable, Mapping


_NAME = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")


class AgentError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Action:
    tool: str
    arguments: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class Tool:
    name: str
    handler: Callable[[Mapping[str, Any], "Memory"], Any]
    description: str = ""
    required_arguments: tuple[str, ...] = ()
    argument_types: Mapping[str, type] = field(default_factory=dict)
    requires_approval: bool = False

    def __post_init__(self) -> None:
        if len(set(self.required_arguments)) != len(self.required_arguments):
            raise AgentError("required argument names must be unique")
        if any(not name for name in self.required_arguments):
            raise AgentError("required argument names must be non-empty")
        if any(not name for name in self.argument_types):
            raise AgentError("argument type names must be non-empty")


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if not _NAME.fullmatch(tool.name):
            raise AgentError("tool name must match the documented identifier format")
        if tool.name in self._tools:
            raise AgentError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise AgentError(f"tool is not allowlisted: {name}") from exc

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))


class Memory:
    """Small in-process FIFO memory with explicit capacity."""
    def __init__(self, max_items: int = 100) -> None:
        if max_items < 0:
            raise ValueError("max_items cannot be negative")
        self.max_items = max_items
        self._items: dict[str, Any] = {}

    def remember(self, key: str, value: Any) -> None:
        if not key:
            raise AgentError("memory key must be non-empty")
        if self.max_items == 0:
            return
        value = json.loads(json.dumps(value, allow_nan=False))
        if key not in self._items and len(self._items) >= self.max_items:
            del self._items[next(iter(self._items))]
        self._items[key] = value

    def recall(self, key: str, default: Any = None) -> Any:
        from copy import deepcopy
        return deepcopy(self._items[key]) if key in self._items else default

    def snapshot(self) -> Mapping[str, Any]:
        return MappingProxyType(json.loads(json.dumps(self._items, allow_nan=False)))


@dataclass(frozen=True, slots=True)
class Step:
    index: int
    tool: str
    status: str
    elapsed_ms: float
    output: Any = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class ExecutionReport:
    status: str
    steps: tuple[Step, ...]
    memory: Mapping[str, Any]

    @property
    def succeeded(self) -> bool:
        return self.status == "succeeded"


class AgentRuntime:
    def __init__(
        self,
        registry: ToolRegistry,
        *,
        max_steps: int = 8,
        max_output_bytes: int = 16_384,
        max_memory_items: int = 100,
    ) -> None:
        if max_steps < 1 or max_output_bytes < 1:
            raise ValueError("execution budgets must be positive")
        self.registry = registry
        self.max_steps = max_steps
        self.max_output_bytes = max_output_bytes
        self.max_memory_items = max_memory_items

    @staticmethod
    def _validate_arguments(tool: Tool, arguments: Mapping[str, Any]) -> None:
        missing = set(tool.required_arguments) - arguments.keys()
        if missing:
            raise AgentError(f"missing required arguments: {sorted(missing)}")
        for name, expected in tool.argument_types.items():
            if name in arguments:
                value = arguments[name]
                valid = type(value) is expected if expected in (str, int, float, bool) else isinstance(value, expected)
                if not valid:
                    raise AgentError(f"argument {name} must be {expected.__name__}")

    def preflight(
        self,
        actions: list[Action],
        *,
        approved_tools: set[str] | frozenset[str] = frozenset(),
    ) -> dict[str, Any]:
        """Check registered contracts without running handlers or authorizing execution."""
        if not isinstance(actions, (list, tuple)) or len(actions) > 10000:
            raise AgentError("invalid preflight plan")
        findings: list[dict[str, Any]] = []
        if len(actions) > self.max_steps:
            findings.append({"step": self.max_steps + 1, "reason": "step_budget"})
        for index, action in enumerate(actions, 1):
            if not isinstance(action, Action) or not isinstance(action.tool, str):
                findings.append({"step": index, "reason": "invalid_action"})
                continue
            try:
                tool = self.registry.get(action.tool)
            except AgentError:
                findings.append({"step": index, "reason": "not_registered"})
                continue
            if tool.requires_approval and tool.name not in approved_tools:
                findings.append({"step": index, "reason": "approval_required"})
            try:
                arguments = dict(action.arguments)
                self._validate_arguments(tool, arguments)
                encoded = json.dumps(arguments, allow_nan=False).encode()
            except (AgentError, TypeError, ValueError, RecursionError):
                findings.append({"step": index, "reason": "invalid_arguments"})
                continue
            if len(encoded) > self.max_output_bytes:
                findings.append({"step": index, "reason": "input_budget"})
        return {"version": 1, "steps": len(actions), "passed": not findings,
                "findings": findings, "execution_authorized": False}

    def run(
        self,
        actions: list[Action],
        memory: Memory | None = None,
        *,
        approved_tools: set[str] | frozenset[str] = frozenset(),
    ) -> ExecutionReport:
        state = memory if memory is not None else Memory(self.max_memory_items)
        if len(actions) > self.max_steps:
            raise AgentError(f"plan exceeds step budget ({self.max_steps})")
        steps: list[Step] = []
        for index, action in enumerate(actions, start=1):
            tool = self.registry.get(action.tool)
            started = monotonic()
            try:
                arguments = dict(action.arguments)
                if tool.requires_approval and tool.name not in approved_tools:
                    raise AgentError(f"tool requires explicit approval: {tool.name}")
                self._validate_arguments(tool, arguments)
                encoded_input = json.dumps(arguments, allow_nan=False).encode()
                if len(encoded_input) > self.max_output_bytes:
                    raise AgentError("tool input exceeds byte budget")
                output = tool.handler(MappingProxyType(arguments), state)
                encoded_output = json.dumps(output, allow_nan=False).encode()
                elapsed = (monotonic() - started) * 1000
                if len(encoded_output) > self.max_output_bytes:
                    raise AgentError("tool output exceeds byte budget")
                steps.append(Step(index, tool.name, "succeeded", elapsed, output))
            except Exception as exc:
                elapsed = (monotonic() - started) * 1000
                steps.append(Step(index, tool.name, "failed", elapsed, error=f"{type(exc).__name__}: {exc}"))
                return ExecutionReport("failed", tuple(steps), state.snapshot())
        return ExecutionReport("succeeded", tuple(steps), state.snapshot())
