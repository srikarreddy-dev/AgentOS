import json
from agentos import Action, AgentRuntime, Tool, ToolRegistry
from agentos.team import Delegation, run_team
from agentos.reporting import summarize
tools=ToolRegistry()
tools.register(Tool("double",lambda args,mem:args["n"]*2))
agents={name:AgentRuntime(tools) for name in ("left","right")}
def plan(history):
    if len(history)>=100: return None
    return Delegation("left" if len(history)%2==0 else "right",Action("double",{"n":len(history)}))
report=run_team(agents,plan,max_steps=101)
assert report.status=="succeeded"
print(json.dumps(summarize(report)))
