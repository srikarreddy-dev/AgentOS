"""Explicit sequential delegation, with a shared step/byte budget and isolated agent memory."""
from dataclasses import dataclass
from copy import deepcopy
import json
from .runtime import AgentRuntime, Action, AgentError, Memory, Step
from .planner import Observation

@dataclass(frozen=True)
class Delegation:
    agent: str
    action: Action

@dataclass(frozen=True)
class TeamStep:
    agent: str
    step: Step

@dataclass(frozen=True)
class TeamReport:
    status: str
    steps: tuple[TeamStep,...]

def run_team(agents, planner, *, max_steps=16, max_bytes=65536, approvals=None):
    """Trusted planner selects registered agent and action; no automatic tool delegation."""
    if type(max_steps) is not int or not 1<=max_steps<=10000 or type(max_bytes) is not int or not 1<=max_bytes<=16*1024*1024:
        raise ValueError("invalid team budget")
    if not agents or len(agents)>64 or any(not isinstance(a,AgentRuntime) for a in agents.values()):
        raise ValueError("invalid agent registry")
    agents=dict(agents)
    memory={name:Memory(runtime.max_memory_items) for name,runtime in agents.items()}
    approvals={k:frozenset(v) for k,v in (approvals or {}).items()}
    used=0
    history=[]
    for _ in range(max_steps):
        choice=planner(tuple(deepcopy(history)))
        if choice is None:
            return TeamReport("succeeded",tuple(history))
        if not isinstance(choice,Delegation) or choice.agent not in agents:
            raise AgentError("unknown delegation target")
        runtime=agents[choice.agent]
        size=len(json.dumps(dict(choice.action.arguments),allow_nan=False).encode())
        if size>max_bytes-used:
            return TeamReport("budget_exhausted",tuple(history))
        used+=size
        report=runtime.run([choice.action],memory[choice.agent],approved_tools=approvals.get(choice.agent,frozenset()))
        step=report.steps[0]
        if report.succeeded:
            size=len(json.dumps(step.output,allow_nan=False).encode())
            if size>max_bytes-used:
                # Tool already ran. Do not expose over-budget output.
                history.append(TeamStep(choice.agent,Step(len(history)+1,step.tool,"failed",step.elapsed_ms,error="team output budget exceeded")))
                return TeamReport("budget_exhausted",tuple(history))
            used+=size
        from dataclasses import replace
        history.append(TeamStep(choice.agent,replace(step,index=len(history)+1)))
        if not report.succeeded:
            return TeamReport("failed",tuple(history))
    return TeamReport("budget_exhausted",tuple(history))
