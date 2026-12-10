"""Bounded dynamic execution with explicit planner and shared memory."""
from dataclasses import dataclass
from typing import Callable
from .runtime import Action, AgentRuntime, ExecutionReport, Memory

@dataclass(frozen=True, slots=True)
class Observation:
    index: int
    tool: str
    status: str
    output: object

def run_planner(runtime: AgentRuntime, planner: Callable[[tuple[Observation,...]], Action | None],
                *, memory: Memory | None = None, approved_tools: frozenset[str] = frozenset()):
    state = memory if memory is not None else Memory(runtime.max_memory_items)
    history = []
    steps = []
    from dataclasses import replace
    from copy import deepcopy
    for index in range(1, runtime.max_steps+1):
        action = planner(tuple(deepcopy(history)))
        if action is None:
            return ExecutionReport("succeeded",tuple(steps),state.snapshot())
        report = runtime.run([action],state,approved_tools=approved_tools)
        step = replace(report.steps[0],index=index)
        steps.append(step)
        history.append(Observation(index,step.tool,step.status,deepcopy(step.output)))
        if not report.succeeded:
            return ExecutionReport("failed",tuple(steps),state.snapshot())
    return ExecutionReport("budget_exhausted",tuple(steps),state.snapshot())
