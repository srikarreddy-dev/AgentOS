"""Versioned, local plan review profiles; never grant runtime approvals."""
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from .plan_policy import inspect_plan
from .runtime import Action, AgentRuntime


@dataclass(frozen=True, slots=True)
class PlanProfile:
    profile_id: str
    revision: int
    allowed_tools: frozenset[str]
    max_steps: int
    sha256: str


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate profile key")
        result[key] = value
    return result


def load_profile(path, expected_sha256=None):
    with Path(path).open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("profile exceeds size limit")
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and expected_sha256 != digest:
        raise ValueError("profile fingerprint mismatch")
    data = json.loads(raw, object_pairs_hook=_unique)
    if not isinstance(data, dict) or set(data) != {
        "schema_version", "profile_id", "revision", "allowed_tools", "max_steps"
    }:
        raise ValueError("invalid profile fields")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValueError("unsupported profile schema")
    name, revision = data["profile_id"], data["revision"]
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
        raise ValueError("invalid profile ID")
    if type(revision) is not int or not 1 <= revision <= 2147483647:
        raise ValueError("invalid revision")
    tools = data["allowed_tools"]
    if not isinstance(tools, list) or len(tools) > 1000:
        raise ValueError("invalid tool list")
    if any(not isinstance(tool, str) or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,63}", tool)
           for tool in tools):
        raise ValueError("invalid tool identifier")
    if len(tools) != len(set(tools)):
        raise ValueError("duplicate tool identifier")
    steps = data["max_steps"]
    if type(steps) is not int or not 0 <= steps <= 10000:
        raise ValueError("invalid profile step limit")
    return PlanProfile(name, revision, frozenset(tools), steps, digest)


def review_plan(runtime: AgentRuntime, actions: list[Action], profile: PlanProfile,
                *, approved_tools=frozenset()):
    """Combine profile policy and registered runtime preflight without running handlers."""
    if not isinstance(actions, (list, tuple)) or len(actions) > 10000:
        raise ValueError("invalid review plan")
    snapshot = list(actions)
    if any(not isinstance(action, Action) for action in snapshot):
        raise ValueError("invalid action")
    policy = inspect_plan([action.tool for action in snapshot],
                          profile.allowed_tools, profile.max_steps)
    registered = runtime.preflight(snapshot, approved_tools=approved_tools)
    return {
        "schema_version": 1,
        "profile": {"profile_id": profile.profile_id, "revision": profile.revision,
                    "sha256": profile.sha256},
        "policy": policy,
        "preflight": registered,
        "passed": policy["passed"] and registered["passed"],
        "execution_authorized": False,
    }


def run_reviewed(runtime: AgentRuntime, actions: list[Action], profile: PlanProfile,
                 *, approved_tools=frozenset(), memory=None):
    """Preflight an entire JSON plan before any handler, then execute its snapshot.

    The caller must supply a trusted profile, registry and approval set. This is
    local enforcement, not a sandbox, transaction or external authorization.
    """
    if not isinstance(actions, (list, tuple)) or len(actions) > min(profile.max_steps, runtime.max_steps):
        raise ValueError("plan exceeds reviewed step budget")
    approvals = frozenset(approved_tools)
    snapshot = []
    for action in actions:
        if not isinstance(action, Action) or not isinstance(action.tool, str):
            raise ValueError("invalid action")
        try:
            arguments = dict(action.arguments)
            if any(not isinstance(key, str) for key in arguments):
                raise ValueError("argument keys must be strings")
            raw = json.dumps(arguments, allow_nan=False).encode()
            if len(raw) > runtime.max_output_bytes:
                raise ValueError("input exceeds byte budget")
            snapshot.append(Action(action.tool, json.loads(raw)))
        except (TypeError, ValueError, RecursionError) as error:
            raise ValueError("invalid reviewed arguments") from error
    review = review_plan(runtime, snapshot, profile, approved_tools=approvals)
    if not review["passed"]:
        raise ValueError("reviewed plan rejected")
    return runtime.run(snapshot, memory, approved_tools=approvals)
