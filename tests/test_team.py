import pytest
from agentos import Action, AgentRuntime, Tool, ToolRegistry, Memory
from agentos.team import Delegation, run_team
from agentos.reporting import summarize

def make_agent():
    tools=ToolRegistry()
    tools.register(Tool("save",lambda args,mem:mem.remember("x",args["x"]) or True))
    tools.register(Tool("read",lambda args,mem:mem.recall("x")))
    tools.register(Tool("restricted",lambda args,mem:True,requires_approval=True))
    return AgentRuntime(tools)

def test_isolated_memory_and_shared_budget():
    actions=[Delegation("a",Action("save",{"x":3})),Delegation("b",Action("read",{})),Delegation("a",Action("read",{}))]
    report=run_team({"a":make_agent(),"b":make_agent()},lambda h: actions[len(h)] if len(h)<len(actions) else None,max_steps=4)
    assert report.status=="succeeded"
    assert [x.step.output for x in report.steps]==[True,None,3]
    assert summarize(report)["by_agent"]=={"a":2,"b":1}
    assert run_team({"a":make_agent()},lambda _:actions[0],max_steps=2).status=="budget_exhausted"

def test_approval_is_per_agent_and_budget_prevents_call():
    report=run_team({"a":make_agent(),"b":make_agent()},lambda _:Delegation("b",Action("restricted",{})),approvals={"a":{"restricted"}})
    assert report.status=="failed"
    report=run_team({"a":make_agent()},lambda _:Delegation("a",Action("save",{"x":"large"})),max_bytes=2)
    assert report.status=="budget_exhausted" and not report.steps

def test_memory_does_not_alias_nested_values():
    m=Memory()
    source={"x":[1]}
    m.remember("k",source)
    source["x"].append(2)
    m.recall("k")["x"].append(3)
    assert m.recall("k")=={"x":[1]}
