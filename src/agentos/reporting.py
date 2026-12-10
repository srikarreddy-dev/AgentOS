"""Payload-free, bounded reporting of team executions."""
from collections import Counter
from .team import TeamReport

def summarize(report: TeamReport):
    counts=Counter(x.agent for x in report.steps)
    return {"status":report.status,"step_count":len(report.steps),
            "by_agent":dict(sorted(counts.items())),
            "failed_steps":sum(x.step.status=="failed" for x in report.steps),
            "elapsed_ms":sum(x.step.elapsed_ms for x in report.steps)}
