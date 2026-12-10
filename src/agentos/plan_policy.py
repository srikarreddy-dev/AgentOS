"""Offline policy inspection; never invokes handlers."""


def inspect_plan(tool_names, allowed_tools, max_steps):
    """Inspect an explicit sequence of tool names, not arbitrary runtime code."""
    if type(max_steps) is not int or not 0 <= max_steps <= 10000:
        raise ValueError("invalid step limit")
    if not isinstance(tool_names, (list, tuple)) or len(tool_names) > 10000:
        raise ValueError("invalid plan")
    if not isinstance(allowed_tools, (set, frozenset)) or len(allowed_tools) > 10000:
        raise ValueError("invalid allowlist")
    for name in (*tool_names, *allowed_tools):
        if not isinstance(name, str) or not name.strip() or len(name) > 128:
            raise ValueError("invalid tool name")
    violations = [{"step": i, "reason": "not_allowed"}
                  for i, name in enumerate(tool_names, 1) if name not in allowed_tools]
    if len(tool_names) > max_steps:
        violations.append({"step": max_steps + 1, "reason": "step_budget"})
    return {"version": 1, "passed": not violations, "steps": len(tool_names),
            "violations": violations, "execution_authorized": False}
