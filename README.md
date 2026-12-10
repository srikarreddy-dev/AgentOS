# AgentOS

[Product guide and edition roadmap](docs/product-guide.md) — usage, limits and planned commercial tiers.

**A bounded, auditable tool-execution runtime for Python.**  
**Version:** 1.0.0-rc.1 · **Status:** Release candidate, not an autonomous-agent platform.

AgentOS executes explicitly supplied tool plans through a registered allowlist. It validates action contracts, applies approval gates, bounds execution and memory, and records metadata-only execution summaries.

## Capabilities

- Explicit tool registry, schemas and duplicate-name rejection.
- Required argument and primitive-type validation.
- Approval gates for tools marked sensitive.
- Bounded action plans, shared step/byte budgets and fail-closed unknown tools.
- Defensive, per-agent memory isolation for sequential team delegation.
- Payload-free SQLite audit summaries and aggregate reporting.

## Quick start

Requires Python 3.11+.

\`\`\`bash
python -m pip install -e .
pytest
python examples/team_demo.py
\`\`\`

## Security model and limits

Registered tool handlers are trusted Python code running in the current process. AgentOS is not a sandbox, container boundary or permission system for arbitrary code. It does not include an LLM provider, autonomous planning model, network policy engine, hard execution timeout or rollback for external side effects. Approval gates are explicit runtime checks and do not replace operating-system or service authorization.

See [security model](docs/security-model.md), [v0.9 implementation notes](docs/v0.9.md) and the [v1.0 release gate](docs/v1.0-release-checklist.md).

## License

MIT; see [LICENSE](LICENSE).
