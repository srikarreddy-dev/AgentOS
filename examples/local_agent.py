from agentos import Action, AgentRuntime, Memory, Tool, ToolRegistry

registry = ToolRegistry()
registry.register(Tool("lookup", lambda args, memory: {"answer": args["question"].upper()}))
registry.register(Tool("remember", lambda args, memory: memory.remember(args["key"], args["value"]) or True))
runtime = AgentRuntime(registry, max_steps=4)
report = runtime.run([
    Action("lookup", {"question": "what is a bounded plan?"}),
    Action("remember", {"key": "last_answer", "value": "WHAT IS A BOUNDED PLAN?"}),
], Memory())
print(report.status)
print(report.memory)
