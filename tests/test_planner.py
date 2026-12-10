from agentos import Action, AgentRuntime, Tool, ToolRegistry
from agentos.planner import run_planner

def test_dynamic_chain_and_budget():
    tools = ToolRegistry()
    tools.register(Tool("double",lambda args,mem: args["x"]*2))
    runtime = AgentRuntime(tools,max_steps=3)
    def plan(history):
        if len(history)==2:
            return None
        return Action("double",{"x":history[-1].output if history else 2})
    report=run_planner(runtime,plan)
    assert report.succeeded
    assert [s.output for s in report.steps]==[4,8]
    assert [s.index for s in report.steps]==[1,2]
    report=run_planner(runtime,lambda _:Action("double",{"x":1}))
    assert report.status=="budget_exhausted" and len(report.steps)==3

def test_approval_stops_dynamic_execution():
    tools=ToolRegistry()
    calls=[]
    tools.register(Tool("sensitive",lambda args,mem:calls.append(1),requires_approval=True))
    report=run_planner(AgentRuntime(tools),lambda _:Action("sensitive",{}))
    assert report.status=="failed" and not calls
