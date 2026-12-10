# Security model and limitations

AgentOS is a deterministic tool executor. It does not include an LLM, planner, shell tool, network tool, browser, or implicit access to external systems. Callers supply a finite action list and explicitly register callable tools. Unknown tools fail closed.

Version 0.2 adds required argument and exact primitive-type contracts plus explicit approval gates for sensitive tools. A tool marked requires_approval will not run unless its name is present in the caller-supplied approved_tools set. This is a local API-level gate, not a secure identity or approval workflow: the caller is responsible for authenticating the approver and protecting that decision.

Plans have a maximum step count. JSON-serializable inputs and outputs have a byte budget. Memory is an in-process FIFO with a configurable item cap. A failed tool stops the plan and is recorded in the trace. The runtime does not sandbox Python handlers, enforce wall-clock timeouts, isolate memory across tenants, encrypt stored values, or guarantee side-effect rollback. Tool authors remain responsible for authorization, input validation and external side effects.

Do not register tools that access secrets or perform destructive actions without independent authorization, approval and audit controls at the application boundary.
