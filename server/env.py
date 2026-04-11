"""Core environment logic for AR glasses support triage."""

from __future__ import annotations

import copy
import re
from typing import Any

from .graders import grade_episode
from .models import (
    EnvState,
    ResetResult,
    StepResult,
    Ticket,
    TriageAction,
    TriageObservation,
)
from .tasks import CLASSIFICATIONS, FIXES, TASK_ORDER, TASKS, list_diagnostics

# Synonym groups for paraphrase-aware ask_user matching.
# Each key is the canonical term; values are surface forms that mean the same thing.
_SYNONYMS: dict[str, list[str]] = {
    "charge": ["charging", "charger", "charged", "cable", "plug", "power"],
    "app": ["application", "software", "install", "installed", "program"],
    "heat": ["hot", "overheat", "overheating", "thermal", "temperature", "warm"],
    "battery": ["drain", "draining", "power", "life"],
    "display": ["screen", "flicker", "flickering", "pixel", "pixels", "visual"],
    "bluetooth": ["bt", "pair", "pairing", "connect", "connection", "wireless"],
    "background": ["running", "process", "processes", "task", "tasks"],
    "led": ["light", "indicator", "lamp"],
}

# Pre-build a flat map: surface_form → canonical_term (and canonical → itself)
_SURFACE_TO_CANONICAL: dict[str, str] = {}
for _canonical, _variants in _SYNONYMS.items():
    _SURFACE_TO_CANONICAL[_canonical] = _canonical
    for _v in _variants:
        _SURFACE_TO_CANONICAL[_v] = _canonical


def _question_matches_keyword(question: str, keyword: str) -> bool:
    """Return True if `keyword` (or any synonym) appears as a whole word in `question`."""
    canonical = _SURFACE_TO_CANONICAL.get(keyword, keyword)
    candidates = [form for form, canon in _SURFACE_TO_CANONICAL.items() if canon == canonical]
    candidates.append(keyword)  # always include the literal keyword
    for form in candidates:
        if re.search(r"\b" + re.escape(form) + r"\b", question, re.IGNORECASE):
            return True
    return False

MAX_STEPS = 12
ASK_USER_LIMIT = 2


class ARTriageEnv:
    def __init__(self) -> None:
        self._task_cursor = 0
        self.reset_episode(TASK_ORDER[0])

    def reset_episode(self, task_id: str | None = None) -> ResetResult:
        if task_id is None:
            task_id = TASK_ORDER[self._task_cursor % len(TASK_ORDER)]
            self._task_cursor += 1
        if task_id not in TASKS:
            task_id = TASK_ORDER[0]

        self._task = copy.deepcopy(TASKS[task_id])
        self._step_count = 0
        self._tool_log: list[dict[str, Any]] = []
        self._asks_used = 0
        self._diagnostics_seen: set[str] = set()
        self._classification: str | None = None
        self._fix: str | None = None
        self._classification_bonus_awarded = False
        self._terminated = False
        self._total_reward = 0.0
        self._reward_history: list[float] = []
        self._final_rubric: dict[str, Any] = {}

        obs = self._make_observation()
        return ResetResult(
            observation=obs,
            done=False,
            info={
                "task_id": task_id,
                "difficulty": self._task["difficulty"],
                "max_steps": MAX_STEPS,
                "allowed_classifications": CLASSIFICATIONS,
                "allowed_fixes": FIXES,
                "allowed_diagnostics": list_diagnostics(),
            },
        )

    def _make_observation(self) -> TriageObservation:
        return TriageObservation(
            ticket=Ticket(**self._task["ticket"]),
            tool_log=self._tool_log.copy(),
            diagnostics_available=list_diagnostics(),
            steps_remaining=max(0, MAX_STEPS - self._step_count),
            classification_committed=self._classification,
            fix_committed=self._fix,
        )

    def step(self, action: TriageAction) -> StepResult:
        if self._terminated:
            return StepResult(
                observation=self._make_observation(),
                reward=0.0,
                done=True,
                info={"error": "episode already terminated"},
            )

        self._step_count += 1
        reward = -0.02 * (1 + (self._step_count / MAX_STEPS) ** 2)
        info: dict[str, Any] = {}
        result_payload: Any = None

        tool = action.tool
        args = action.args or {}

        if tool == "ask_user":
            question = str(args.get("question", "")).lower()
            if self._asks_used >= ASK_USER_LIMIT:
                result_payload = {
                    "response": "(user is irritated, no more questions allowed)"
                }
                reward -= 0.05
            else:
                self._asks_used += 1
                responses = self._task["simulated_user_responses"]
                chosen = responses.get("default", "I don't know.")
                for keyword, resp in responses.items():
                    if keyword != "default" and _question_matches_keyword(question, keyword):
                        chosen = resp
                        break
                result_payload = {"response": chosen}

        elif tool == "run_diagnostic":
            probe = args.get("probe")
            if probe not in list_diagnostics():
                result_payload = {"error": f"unknown probe: {probe}"}
                reward -= 0.10
                info["error"] = f"unknown probe: {probe}"
            elif probe in self._diagnostics_seen:
                result_payload = {
                    "note": "redundant probe, cached result",
                    "data": self._task["telemetry"].get(probe, {}),
                }
                reward -= 0.05
            else:
                self._diagnostics_seen.add(probe)
                result_payload = {"data": self._task["telemetry"].get(probe, {})}
                if probe in self._task.get("relevant_probes", []):
                    reward += 0.10
                else:
                    reward += 0.02

        elif tool == "classify":
            label = args.get("label")
            if label not in CLASSIFICATIONS:
                result_payload = {"error": f"unknown classification: {label}"}
                reward -= 0.10
                info["error"] = f"unknown classification: {label}"
            else:
                self._classification = label
                result_payload = {"committed": label}
                if (
                    label == self._task["correct_classification"]
                    and not self._classification_bonus_awarded
                ):
                    reward += 0.05
                    self._classification_bonus_awarded = True

        elif tool == "apply_fix":
            fix = args.get("fix")
            if fix not in FIXES:
                result_payload = {"error": f"unknown fix: {fix}"}
                reward -= 0.10
                info["error"] = f"unknown fix: {fix}"
            else:
                self._fix = fix
                result_payload = {"committed": fix, "terminal": True}
                if fix.startswith("rma_") and fix != self._task["correct_fix"]:
                    reward -= 0.30
                self._terminated = True

        elif tool == "escalate":
            result_payload = {"escalated": True, "terminal": True}
            self._terminated = True
        else:
            result_payload = {"error": f"unknown tool: {tool}"}
            reward -= 0.10
            info["error"] = f"unknown tool: {tool}"

        self._tool_log.append(
            {"tool": tool, "args": args, "result": result_payload, "step": self._step_count}
        )

        if not self._terminated and self._step_count >= MAX_STEPS:
            self._terminated = True
            info["timeout"] = True

        if self._terminated:
            terminal_score, rubric = grade_episode(
                task=self._task,
                tool_log=self._tool_log,
                classification_committed=self._classification,
                fix_committed=self._fix,
                step_count=self._step_count,
                max_steps=MAX_STEPS,
            )
            reward += terminal_score
            info["terminal_score"] = terminal_score
            info["rubric"] = rubric
            self._final_rubric = rubric

        self._total_reward += reward
        self._reward_history.append(reward)

        return StepResult(
            observation=self._make_observation(),
            reward=round(reward, 4),
            done=self._terminated,
            info=info | {"tool_result": result_payload},
        )

    def state(self) -> EnvState:
        return EnvState(
            task_id=self._task["task_id"],
            step_count=self._step_count,
            max_steps=MAX_STEPS,
            total_reward=round(self._total_reward, 4),
            history=self._tool_log.copy(),
            terminated=self._terminated,
            classification_committed=self._classification,
            fix_committed=self._fix,
        )

    @property
    def task_id(self) -> str:
        return self._task["task_id"]

    @property
    def final_rubric(self) -> dict[str, Any]:
        return self._final_rubric
