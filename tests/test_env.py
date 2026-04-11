"""Tests for the AR Triage environment core logic."""

from __future__ import annotations

import pytest

from server.env import ARTriageEnv, MAX_STEPS, _question_matches_keyword
from server.models import TriageAction
from server.tasks import CLASSIFICATIONS, FIXES, TASK_ORDER, list_diagnostics


class TestEnvReset:
    """Tests for environment reset behavior."""

    def test_reset_returns_observation(self) -> None:
        env = ARTriageEnv()
        result = env.reset_episode("easy_charging_fault")
        assert result.observation is not None
        assert result.observation.ticket.ticket_id == "TKT-1001"
        assert result.done is False

    def test_reset_default_task(self) -> None:
        env = ARTriageEnv()
        result = env.reset_episode()
        assert result.observation is not None
        assert result.observation.steps_remaining == MAX_STEPS

    def test_reset_unknown_task_falls_back(self) -> None:
        env = ARTriageEnv()
        result = env.reset_episode("nonexistent_task")
        assert result.observation.ticket.ticket_id == "TKT-1001"  # falls back to easy

    def test_reset_clears_state(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        env.step(TriageAction(tool="run_diagnostic", args={"probe": "power_log"}))
        result = env.reset_episode("easy_charging_fault")
        assert result.observation.tool_log == []
        assert result.observation.steps_remaining == MAX_STEPS

    def test_reset_info_contains_metadata(self) -> None:
        env = ARTriageEnv()
        result = env.reset_episode("easy_charging_fault")
        assert result.info["task_id"] == "easy_charging_fault"
        assert result.info["difficulty"] == "easy"
        assert result.info["max_steps"] == MAX_STEPS
        assert set(result.info["allowed_classifications"]) == set(CLASSIFICATIONS)
        assert set(result.info["allowed_fixes"]) == set(FIXES)

    def test_reset_round_robin(self) -> None:
        env = ARTriageEnv()
        task_ids = []
        for _ in range(len(TASK_ORDER) * 2):
            result = env.reset_episode()
            task_ids.append(result.info["task_id"])
        assert task_ids[: len(TASK_ORDER)] == TASK_ORDER
        assert task_ids[len(TASK_ORDER) :] == TASK_ORDER

    def test_extended_tasks_are_registered(self) -> None:
        env = ARTriageEnv()
        result = env.reset_episode("easy_bluetooth_failure")
        assert result.info["task_id"] == "easy_bluetooth_failure"
        assert "bluetooth_log" in result.observation.diagnostics_available


class TestEnvDiagnostics:
    """Tests for diagnostic probe actions."""

    def test_valid_diagnostic_returns_data(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="run_diagnostic", args={"probe": "power_log"}))
        assert "data" in result.info.get("tool_result", {})
        assert result.reward > -0.02  # should get positive reward for relevant probe

    def test_relevant_probe_reward(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="run_diagnostic", args={"probe": "power_log"}))
        # power_log is relevant for easy task: +0.10 - 0.02 step cost = 0.08
        assert result.reward == pytest.approx(0.08, abs=0.01)

    def test_irrelevant_probe_small_reward(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="run_diagnostic", args={"probe": "bluetooth_log"}))
        # bluetooth_log is not relevant: +0.02 - 0.02 step cost = 0.00
        assert result.reward == pytest.approx(0.00, abs=0.01)

    def test_redundant_probe_penalty(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        env.step(TriageAction(tool="run_diagnostic", args={"probe": "power_log"}))
        result = env.step(TriageAction(tool="run_diagnostic", args={"probe": "power_log"}))
        # redundant: -0.05 - 0.02 step cost = -0.07
        assert result.reward < 0

    def test_unknown_probe_error(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="run_diagnostic", args={"probe": "nonexistent"}))
        assert result.info.get("error") is not None
        assert result.reward < 0

    def test_all_valid_probes(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        for probe in list_diagnostics():
            result = env.step(TriageAction(tool="run_diagnostic", args={"probe": probe}))
            assert result.info.get("error") is None


class TestEnvClassification:
    """Tests for classification actions."""

    def test_valid_classification(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="classify", args={"label": "charging_hardware_fault"}))
        assert result.observation.classification_committed == "charging_hardware_fault"
        assert result.done is False  # classify doesn't end the episode

    def test_correct_classification_bonus(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="classify", args={"label": "charging_hardware_fault"}))
        # +0.05 bonus - 0.02 step cost = 0.03
        assert result.reward == pytest.approx(0.03, abs=0.01)

    def test_wrong_classification_no_bonus(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="classify", args={"label": "thermal_throttling"}))
        # no bonus, just step cost: -0.02
        assert result.reward == pytest.approx(-0.02, abs=0.01)

    def test_correct_classification_bonus_only_once(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        first = env.step(TriageAction(tool="classify", args={"label": "charging_hardware_fault"}))
        second = env.step(TriageAction(tool="classify", args={"label": "charging_hardware_fault"}))
        assert first.reward == pytest.approx(0.03, abs=0.01)
        assert second.reward == pytest.approx(-0.02, abs=0.01)

    def test_invalid_classification_error(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="classify", args={"label": "not_a_real_label"}))
        assert result.info.get("error") is not None


class TestEnvFix:
    """Tests for apply_fix actions."""

    def test_apply_fix_terminates(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="apply_fix", args={"fix": "rma_charging_module"}))
        assert result.done is True

    def test_correct_fix_gets_terminal_score(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        env.step(TriageAction(tool="run_diagnostic", args={"probe": "power_log"}))
        env.step(TriageAction(tool="classify", args={"label": "charging_hardware_fault"}))
        result = env.step(TriageAction(tool="apply_fix", args={"fix": "rma_charging_module"}))
        assert result.done is True
        assert result.info.get("terminal_score", 0) > 0.5

    def test_wrong_rma_penalty(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("hard_misleading_battery")
        result = env.step(TriageAction(tool="apply_fix", args={"fix": "rma_charging_module"}))
        assert result.done is True
        # Should get -0.30 penalty for wrong RMA

    def test_invalid_fix_error(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="apply_fix", args={"fix": "not_a_real_fix"}))
        assert result.info.get("error") is not None

    def test_step_after_termination_noop(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        env.step(TriageAction(tool="apply_fix", args={"fix": "rma_charging_module"}))
        result = env.step(TriageAction(tool="run_diagnostic", args={"probe": "power_log"}))
        assert result.done is True
        assert result.reward == 0.0


class TestEnvEscalate:
    """Tests for escalation."""

    def test_escalate_terminates(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="escalate", args={}))
        assert result.done is True

    def test_escalate_no_fix_bonus(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="escalate", args={}))
        # No classification or fix bonus, just terminal grading
        assert result.info.get("terminal_score", 0) < 0.5


class TestEnvAskUser:
    """Tests for ask_user action."""

    def test_ask_user_returns_response(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="ask_user", args={"question": "Did the charge LED come on?"}))
        tool_result = result.info.get("tool_result", {})
        assert "response" in tool_result

    def test_ask_user_keyword_matching(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="ask_user", args={"question": "Did the LED come on?"}))
        tool_result = result.info.get("tool_result", {})
        assert "LED" in tool_result["response"] or "led" in tool_result["response"].lower()

    def test_ask_user_limit(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        env.step(TriageAction(tool="ask_user", args={"question": "Q1"}))
        env.step(TriageAction(tool="ask_user", args={"question": "Q2"}))
        result = env.step(TriageAction(tool="ask_user", args={"question": "Q3"}))
        tool_result = result.info.get("tool_result", {})
        assert "irritated" in tool_result["response"]


class TestAskUserSynonyms:
    """Tests for paraphrase-aware ask_user keyword matching."""

    def test_synonym_matches_keyword(self) -> None:
        # "charger" should match the "charge" keyword
        assert _question_matches_keyword("Did the charger work?", "charge") is True

    def test_inflected_form_matches(self) -> None:
        # "charging" should match the "charge" keyword
        assert _question_matches_keyword("Is it charging now?", "charge") is True

    def test_word_boundary_no_false_positive(self) -> None:
        # "combat" contains "bat" but should NOT match "battery"
        assert _question_matches_keyword("I use it in combat situations", "battery") is False

    def test_unrelated_word_no_match(self) -> None:
        assert _question_matches_keyword("What is the weather today?", "charge") is False

    def test_synonym_triggers_correct_response_in_env(self) -> None:
        # "charger" in the question should match the "charge" keyword in easy_charging_fault
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="ask_user", args={"question": "Have you tried a different charger?"}))
        response = result.info["tool_result"]["response"]
        # Should get the "charge" response, not the default "I don't know"
        assert "charger" in response.lower() or "cable" in response.lower()

    def test_default_returned_when_no_match(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        result = env.step(TriageAction(tool="ask_user", args={"question": "What color is it?"}))
        response = result.info["tool_result"]["response"]
        assert "don't know" in response.lower()


class TestEnvStepBudget:
    """Tests for step budget enforcement."""

    def test_step_budget_terminates(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        for i in range(MAX_STEPS):
            result = env.step(TriageAction(tool="run_diagnostic", args={"probe": list_diagnostics()[i % len(list_diagnostics())]}))
        assert result.done is True

    def test_steps_remaining_decrements(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        for i in range(3):
            result = env.step(TriageAction(tool="run_diagnostic", args={"probe": list_diagnostics()[i]}))
        assert result.observation.steps_remaining == MAX_STEPS - 3


class TestEnvState:
    """Tests for state introspection."""

    def test_state_reflects_actions(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        env.step(TriageAction(tool="run_diagnostic", args={"probe": "power_log"}))
        state = env.state()
        assert state.step_count == 1
        assert len(state.history) == 1
        assert state.terminated is False


class TestFullEpisodes:
    """Integration tests: run full optimal episodes."""

    def test_easy_optimal_path(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("easy_charging_fault")
        env.step(TriageAction(tool="run_diagnostic", args={"probe": "power_log"}))
        env.step(TriageAction(tool="classify", args={"label": "charging_hardware_fault"}))
        result = env.step(TriageAction(tool="apply_fix", args={"fix": "rma_charging_module"}))
        assert result.done is True
        assert result.info["terminal_score"] >= 0.9

    def test_medium_optimal_path(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("medium_flicker_diagnosis")
        env.step(TriageAction(tool="run_diagnostic", args={"probe": "thermal_log"}))
        env.step(TriageAction(tool="run_diagnostic", args={"probe": "display_log"}))
        env.step(TriageAction(tool="classify", args={"label": "thermal_throttling"}))
        result = env.step(TriageAction(tool="apply_fix", args={"fix": "firmware_update"}))
        assert result.done is True
        assert result.info["terminal_score"] >= 0.9

    def test_hard_optimal_path(self) -> None:
        env = ARTriageEnv()
        env.reset_episode("hard_misleading_battery")
        env.step(TriageAction(tool="run_diagnostic", args={"probe": "power_log"}))
        env.step(TriageAction(tool="run_diagnostic", args={"probe": "process_log"}))
        env.step(TriageAction(tool="classify", args={"label": "rogue_background_process"}))
        result = env.step(TriageAction(tool="apply_fix", args={"fix": "user_education_uninstall_app"}))
        assert result.done is True
        assert result.info["terminal_score"] >= 0.9
