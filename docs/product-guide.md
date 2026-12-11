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

## Versioned plan review profiles (local collaboration preview)

Example JSON: `{"schema_version":1,"profile_id":"ops","revision":4,"allowed_tools":["read","write"],"max_steps":2}`. Use `from agentos.plan_profile import load_profile, review_plan`. Load the reviewed file with `load_profile(path, expected_sha256=digest)` and call `review_plan(runtime, actions, profile)`. A profile limits tool names and steps, while registered preflight checks arguments, input budget and required approvals. Both checks must pass; profiles do not grant approvals. Approved tools must be separately supplied by a trusted caller. Reports include profile ID, revision and exact-byte digest but always mark execution_authorized false. Neither review nor loading executes tool handlers. This is an offline advisory check, not enforcement on subsequent run calls, hosted access control or an execution sandbox.

## Metadata-only execution receipts (audit preview)

Call `execution_receipt(report, "run-1")` from `agentos.audit_receipt` after a completed `AgentRuntime.run`. The receipt chains step indices, registered tool names and status with SHA-256 and binds the final run status and run ID. Arguments, outputs, error text, memory and timing are excluded. Use `verify_receipt(receipt, expected_sha256)` with an independently trusted receipt digest to detect edits, reordering and truncation. Tool names and run identifiers can still be sensitive. This records only a returned execution report; exceptions before a report is returned, external effects and interrupted processes are not captured. It is not signed, durable, immutable or comprehensive audit logging, and it never grants execution permission.

## Release source inventory

Run `python3 tools/release_inventory.py > /tmp/source-inventory.json` from a clean repository root and `python3 tools/release_inventory.py --verify /tmp/source-inventory.json` against the same revision. CI tests the inventory tool and archives a bounded, deterministic manifest of tracked regular files, Git blob IDs and SHA-256 hashes of checkout bytes. Dirty tracked files and unsupported file types fail closed; untracked files are intentionally excluded. This requires a trusted checkout with no concurrent writer, and line-ending conversion can change hashes. It is a source inventory, not a dependency SBOM, signed provenance, reproducible binary build or security certification. Retain the manifest independently.

## Reviewed execution entry point

Use `run_reviewed(runtime, actions, profile, approved_tools={...})` from `agentos.plan_profile` to enforce a trusted profile against a JSON-normalized snapshot of the entire plan before any handler runs. The runtime still checks per-step approval and argument budgets. Rejection raises `ValueError` before execution. JSON normalization converts tuples to lists and callers should use JSON-compatible argument contracts. The approval set must come from a trusted caller; the profile does not grant approval. This does not sandbox handlers, prevent external effects, roll back partial execution or make mutable registries safe against concurrent modification. Use a trusted registry without concurrent writers. The existing `run` method remains available and does not enforce the profile.

## Package verification

CI builds the source distribution and wheel, checks distribution metadata with Twine, installs the wheel in a fresh virtual environment outside the source tree, runs pip check and imports the installed module. It archives the packages and SHA-256 checksums as CI artifacts. This is package validation, not publication to a package registry, independent reproducibility or stable release approval. The current release-candidate version is unchanged.
