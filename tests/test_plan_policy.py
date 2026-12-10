import pytest

from agentos.plan_policy import inspect_plan


def test_policy():
    assert inspect_plan(["read"], {"read"}, 1)["passed"]
    result = inspect_plan(["read", "write"], {"read"}, 1)
    assert result["violations"] == [{"step": 2, "reason": "not_allowed"},
                                    {"step": 2, "reason": "step_budget"}]
    assert result["execution_authorized"] is False


def test_bad_inputs():
    with pytest.raises(ValueError):
        inspect_plan(["read"], {"read"}, True)
    with pytest.raises(ValueError):
        inspect_plan([""], {"read"}, 1)
