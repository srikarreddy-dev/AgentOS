# AgentOS

A bounded, auditable executor for explicitly supplied agent tool plans. No model provider or external API is required.

## Quick start

    python -m pip install -e .
    python examples/local_agent.py
    pytest

## v0.1.0

- Explicit tool allowlist and duplicate-name rejection.
- Finite action plans with a step budget.
- JSON input/output validation and byte budgets.
- Bounded FIFO in-memory state.
- Per-step status, elapsed time and failure trace.
- Fail-closed behavior for unknown tools and stop-on-error execution.

This is an orchestration substrate, not an autonomous agent or production sandbox. See docs/security-model.md.
