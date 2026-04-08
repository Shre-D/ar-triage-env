"""Deterministic grading for a single triage episode."""

from __future__ import annotations

from typing import Any


def grade_episode(
    task: dict[str, Any],
    tool_log: list[dict[str, Any]],
    classification_committed: str | None,
    fix_committed: str | None,
    step_count: int,
    max_steps: int,
) -> tuple[float, dict[str, Any]]:
    rubric: dict[str, Any] = {}

    cls_score = 0.0
    if classification_committed == task["correct_classification"]:
        cls_score = 0.50
    rubric["classification"] = {
        "got": classification_committed,
        "expected": task["correct_classification"],
        "score": cls_score,
    }

    fix_score = 0.0
    if fix_committed == task["correct_fix"]:
        fix_score = 0.30
    rubric["fix"] = {
        "got": fix_committed,
        "expected": task["correct_fix"],
        "score": fix_score,
    }

    diagnostics_called = [
        e["args"].get("probe")
        for e in tool_log
        if e["tool"] == "run_diagnostic"
    ]
    redundant = len(diagnostics_called) - len(set(diagnostics_called))
    efficiency_score = 0.0
    if step_count <= max_steps and redundant == 0 and step_count > 0:
        min_req = task.get("min_diagnostics_required", 1)
        if len(set(diagnostics_called)) <= min_req + 2:
            efficiency_score = 0.10
        else:
            efficiency_score = 0.05
    rubric["efficiency"] = {
        "steps": step_count,
        "max_steps": max_steps,
        "redundant_diagnostics": redundant,
        "score": efficiency_score,
    }

    relevant = set(task.get("relevant_probes", []))
    used = set(diagnostics_called)
    evidence_score = 0.0
    if relevant and relevant.issubset(used):
        evidence_score = 0.10
    elif relevant and (relevant & used):
        evidence_score = 0.05
    rubric["evidence"] = {
        "required_probes": sorted(relevant),
        "used_probes": sorted(used),
        "score": evidence_score,
    }

    total = cls_score + fix_score + efficiency_score + evidence_score
    total = max(1e-9, min(1.0 - 1e-9, total))
    rubric["total"] = total
    return total, rubric
