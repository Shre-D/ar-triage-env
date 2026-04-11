"""Deterministic grading for a single triage episode."""

from __future__ import annotations

from typing import Any

CAUSAL_ADJACENCY: dict[str, dict[str, float]] = {
    "thermal_throttling":        {"display_panel_degradation": 0.20, "firmware_bug": 0.10},
    "firmware_bug":              {"thermal_throttling": 0.15, "charging_hardware_fault": 0.10},
    "display_panel_degradation": {"thermal_throttling": 0.20},
    "rogue_background_process":  {"charging_hardware_fault": 0.05},
    "capture_led_fault":         {"display_panel_degradation": 0.10},
}


def grade_episode(
    task: dict[str, Any],
    tool_log: list[dict[str, Any]],
    classification_committed: str | None,
    fix_committed: str | None,
    step_count: int,
    max_steps: int,
) -> tuple[float, dict[str, Any]]:
    rubric: dict[str, Any] = {}

    correct_cls = task["correct_classification"]
    cls_score = 0.0
    if classification_committed == correct_cls:
        cls_score = 0.50
    elif classification_committed is not None:
        adjacent = CAUSAL_ADJACENCY.get(correct_cls, {})
        cls_score = adjacent.get(classification_committed, 0.0)
    rubric["classification"] = {
        "got": classification_committed,
        "expected": correct_cls,
        "score": cls_score,
    }

    fix_score = 0.0
    if (
        fix_committed == task["correct_fix"]
        and classification_committed == correct_cls
    ):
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
    diagnostics_called = [p for p in diagnostics_called if p is not None]

    redundant = len(diagnostics_called) - len(set(diagnostics_called))
    base_efficiency = 0.0
    if redundant == 0 and step_count > 0:
        min_req = task.get("min_diagnostics_required", 1)
        unique_diags = len(set(diagnostics_called))
        step_budget = min_req + 4
        if unique_diags <= min_req + 1 and step_count <= step_budget:
            base_efficiency = 0.10
        elif unique_diags <= min_req + 2:
            base_efficiency = 0.05

    commit_step = next(
        (e["step"] for e in tool_log if e["tool"] == "apply_fix"), step_count
    )
    commit_efficiency = 1.0 - (commit_step / max_steps)
    efficiency_score = base_efficiency * (0.7 + 0.3 * commit_efficiency)

    rubric["efficiency"] = {
        "steps": step_count,
        "commit_step": commit_step,
        "max_steps": max_steps,
        "redundant_diagnostics": redundant,
        "score": round(efficiency_score, 4),
    }

    relevant = set(task.get("relevant_probes", []))
    used = set(diagnostics_called)
    evidence_score = 0.0
    if relevant:
        overlap = len(relevant & used)
        evidence_score = round((overlap / len(relevant)) * 0.10, 4)
    rubric["evidence"] = {
        "required_probes": sorted(relevant),
        "used_probes": sorted(used),
        "score": evidence_score,
    }

    total = cls_score + fix_score + efficiency_score + evidence_score
    total = max(0.01, min(0.99, total))
    rubric["total"] = total
    return total, rubric
