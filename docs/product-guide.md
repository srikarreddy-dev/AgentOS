# AgentOS — product guide and edition specification

**Public engineering preview; no paid edition is available.** Product focus: Offline AI-agent tool governance. Existing core and merged preview are implemented; remaining tiers are proposed requirements.

## Setup and first workflow

Python 3.11+. Install with `python -m pip install -e .`, then run `pytest` and `python examples/team_demo.py`.

Use `from agentos.plan_policy import inspect_plan; print(inspect_plan(["read", "write"], {"read"}, 1))`. It reports a denied tool and step-budget violation. The report always sets execution_authorized to false; it never calls a handler. Runtime permissions and OS/service authorization remain separate.

## Verification and troubleshooting

- Run README verification commands on the checked-out revision, where permitted.
- [Post-merge CI evidence](https://github.com/srikarreddy-dev/AgentOS/actions/runs/48640282232) is historical, not a warranty.
- Use synthetic inputs. Report revision, environment, configuration and sanitized errors; never submit secrets.
- Do not infer safety or correctness from a missing finding or failed report.

## Edition specification

| Edition | Scope | Release requirement |
|---|---|---|
| Community | Existing documented core | Available; version and limitations in README |
| Pro | Offline allowlist and registered-plan preflight; versioned plan-policy profiles and durable metadata-only decision evidence | Preview implemented; remaining features require documented API, positive and negative tests, clean-install verification and versioned outputs |
| Team | Scoped agent/team policy distribution, explicit approval workflow and review history | Planned; demonstrate scope isolation, authorized collaboration, configuration history and conflict handling |
| Enterprise | Isolated execution, external identity, durable audit, secrets handling and independent threat-model review | Planned; threat model, least privilege, recovery/retention tests, independent review and support terms |
| Commercial/OEM | Support, integration and separately negotiated add-ons | Not offered; ownership, dependency and written agreement review required |

## Security and operational boundaries

Trusted Python handlers execute in the current process. Not a sandbox, autonomous platform or OS permission boundary. No service-level agreement, hosted service or compliance certification is promised.

## Licensing and distribution

Existing MIT grants remain unchanged. Publicly released preview code is not proprietary or paywalled. Future paid offerings may provide support, managed services or separately developed add-ons after rights and dependency review. This guide sets no commercial terms, pricing, or entitlement service and grants no additional rights.

## Release checklist

- [ ] Confirm ownership and approved license/notices.
- [ ] Complete remaining Pro functionality with end-to-end tests.
- [ ] Complete Team and Enterprise isolation, governance and audit controls.
- [ ] Publish versioned artifacts, user/administrator guides and upgrade/rollback notes.
- [ ] Independently review release and document support/security contact arrangements.

## Registered-plan preflight preview

Call `runtime.preflight(actions, approved_tools={"read"})` on an AgentRuntime to check registered tools, approvals, argument contracts, JSON input size and step limits without invoking a handler. Findings contain a step and reason, not argument values. Passing does not reserve permissions, validate external effects or authorize execution. Recheck all controls at runtime; trusted handlers and OS/service authorization remain separate.
