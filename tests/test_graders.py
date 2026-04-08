"""Tests for the grading logic."""

from __future__ import annotations

import pytest

from server.graders import grade_episode
from server.tasks import TASKS


class TestGradeEpisode:
    """Tests for the deterministic grader."""

    def _make_tool_log(self, probes: list[str], classify: str | None = None, fix: str | None = None) -> list[dict]:
        log = []
        for i, probe in enumerate(probes, 1):
            log.append({"tool": "run_diagnostic", "args": {"probe": probe}, "step": i})
        step = len(probes) + 1
        if classify:
            log.append({"tool": "classify", "args": {"label": classify}, "step": step})
            step += 1
        if fix:
            log.append({"tool": "apply_fix", "args": {"fix": fix}, "step": step})
        return log

    def test_perfect_score_easy(self) -> None:
        task = TASKS["easy_charging_fault"]
        log = self._make_tool_log(["power_log"], "charging_hardware_fault", "rma_charging_module")
        score, rubric = grade_episode(task, log, "charging_hardware_fault", "rma_charging_module", 3, 12)
        assert score == pytest.approx(1.0, abs=0.01)

    def test_perfect_score_medium(self) -> None:
        task = TASKS["medium_flicker_diagnosis"]
        log = self._make_tool_log(["thermal_log", "display_log"], "thermal_throttling", "firmware_update")
        score, rubric = grade_episode(task, log, "thermal_throttling", "firmware_update", 4, 12)
        assert score == pytest.approx(1.0, abs=0.01)

    def test_perfect_score_hard(self) -> None:
        task = TASKS["hard_misleading_battery"]
        log = self._make_tool_log(["power_log", "process_log"], "rogue_background_process", "user_education_uninstall_app")
        score, rubric = grade_episode(task, log, "rogue_background_process", "user_education_uninstall_app", 4, 12)
        assert score == pytest.approx(1.0, abs=0.01)

    def test_wrong_classification_loses_half(self) -> None:
        task = TASKS["easy_charging_fault"]
        log = self._make_tool_log(["power_log"], "thermal_throttling", "rma_charging_module")
        score, rubric = grade_episode(task, log, "thermal_throttling", "rma_charging_module", 3, 12)
        assert rubric["classification"]["score"] == 0.0
        # fix score is 0 when classification is wrong, lucky fixes dont count
        assert rubric["fix"]["score"] == 0.0

    def test_wrong_fix_loses_030(self) -> None:
        task = TASKS["easy_charging_fault"]
        log = self._make_tool_log(["power_log"], "charging_hardware_fault", "firmware_update")
        score, rubric = grade_episode(task, log, "charging_hardware_fault", "firmware_update", 3, 12)
        assert rubric["classification"]["score"] == 0.50
        assert rubric["fix"]["score"] == 0.0

    def test_no_classification_no_fix(self) -> None:
        task = TASKS["easy_charging_fault"]
        log = self._make_tool_log(["power_log"])
        score, rubric = grade_episode(task, log, None, None, 1, 12)
        assert rubric["classification"]["score"] == 0.0
        assert rubric["fix"]["score"] == 0.0

    def test_redundant_probes_lose_efficiency(self) -> None:
        task = TASKS["easy_charging_fault"]
        log = self._make_tool_log(["power_log", "power_log"], "charging_hardware_fault", "rma_charging_module")
        score, rubric = grade_episode(task, log, "charging_hardware_fault", "rma_charging_module", 4, 12)
        assert rubric["efficiency"]["score"] == 0.0
        assert rubric["efficiency"]["redundant_diagnostics"] == 1

    def test_partial_evidence(self) -> None:
        task = TASKS["medium_flicker_diagnosis"]
        log = self._make_tool_log(["thermal_log"], "thermal_throttling", "firmware_update")
        score, rubric = grade_episode(task, log, "thermal_throttling", "firmware_update", 3, 12)
        assert rubric["evidence"]["score"] == 0.05  # partial

    def test_full_evidence(self) -> None:
        task = TASKS["medium_flicker_diagnosis"]
        log = self._make_tool_log(["thermal_log", "display_log"], "thermal_throttling", "firmware_update")
        score, rubric = grade_episode(task, log, "thermal_throttling", "firmware_update", 4, 12)
        assert rubric["evidence"]["score"] == 0.10

    def test_score_clipped_to_01(self) -> None:
        task = TASKS["easy_charging_fault"]
        log = self._make_tool_log(["power_log"], "charging_hardware_fault", "rma_charging_module")
        score, _ = grade_episode(task, log, "charging_hardware_fault", "rma_charging_module", 3, 12)
        assert 0.0 < score < 1.0
