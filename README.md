# AgentOS

## v0.9.0 development preview

Explicit multi-agent delegation, isolated memories, shared step and byte budgets, scoped approvals, defensive JSON memory copies and metadata-only summaries. See [milestones and limits](docs/v0.9.md). AI-assisted educational implementation.

## v0.4.0 milestone

Planner callback selects one action at a time from a read-only metadata history. The same runtime contracts and approvals apply; one global step limit and stop-on-failure. No external LLM or sandbox.

## v0.3.0 milestone

AuditStore records completed execution reports transactionally in SQLite, excluding arguments, output, memory and error text. It is not crash-safe execution journaling or a tamper-proof audit service.

A bounded, auditable executor for explicitly supplied agent tool plans. No model provider or external API is required.

## Quick start

    python -m pip install -e .
    pytest

## v0.2.0

- Explicit tool allowlist and duplicate-name rejection.
- Required argument and primitive-type contracts.
- Explicit approval gates for tools marked sensitive.
- Finite action plans with a step budget.
- JSON input/output validation and byte budgets.
- Bounded FIFO in-memory state and per-step execution trace.
- Fail-closed behavior for unknown tools and unapproved actions.

This is an orchestration substrate, not an autonomous agent or production sandbox. See docs/security-model.md.
