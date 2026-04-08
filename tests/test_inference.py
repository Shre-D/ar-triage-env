"""Tests for inference.py parsing, validation, and prompt building."""

from __future__ import annotations

import json

import pytest

from inference import (
    build_user_prompt,
    parse_action,
    validate_action,
    VALID_CLASSIFICATIONS,
    VALID_FIXES,
    VALID_PROBES,
    VALID_TOOLS,
)


class TestParseAction:
    """Tests for the parse_action function."""

    def test_clean_json(self) -> None:
        text = '{"tool": "run_diagnostic", "args": {"probe": "power_log"}}'
        result = parse_action(text)
        assert result["tool"] == "run_diagnostic"
        assert result["args"]["probe"] == "power_log"

    def test_json_with_markdown_fences(self) -> None:
        text = '```json\n{"tool": "classify", "args": {"label": "thermal_throttling"}}\n```'
        result = parse_action(text)
        assert result["tool"] == "classify"
        assert result["args"]["label"] == "thermal_throttling"

    def test_json_after_thought_block(self) -> None:
        text = (
            'THOUGHT: The user reports charging issues. I should check the power log.\n'
            '{"tool": "run_diagnostic", "args": {"probe": "power_log"}}'
        )
        result = parse_action(text)
        assert result["tool"] == "run_diagnostic"

    def test_json_with_surrounding_text(self) -> None:
        text = 'Let me check the power log: {"tool": "run_diagnostic", "args": {"probe": "power_log"}} done.'
        result = parse_action(text)
        assert result["tool"] == "run_diagnostic"

    def test_empty_string_returns_escalate(self) -> None:
        result = parse_action("")
        assert result["tool"] == "escalate"

    def test_garbage_returns_escalate(self) -> None:
        result = parse_action("I don't know what to do here")
        assert result["tool"] == "escalate"

    def test_json_missing_args_adds_empty(self) -> None:
        text = '{"tool": "escalate"}'
        result = parse_action(text)
        assert result["tool"] == "escalate"
        assert result["args"] == {}

    def test_nested_json_in_thought(self) -> None:
        text = (
            'THOUGHT: The telemetry shows {"charging_ic_status": "FAULT_CODE_0x42"} '
            'which is a fault. I will classify.\n'
            '{"tool": "classify", "args": {"label": "charging_hardware_fault"}}'
        )
        result = parse_action(text)
        assert result["tool"] == "classify"

    def test_apply_fix(self) -> None:
        text = '{"tool": "apply_fix", "args": {"fix": "rma_charging_module"}}'
        result = parse_action(text)
        assert result["tool"] == "apply_fix"
        assert result["args"]["fix"] == "rma_charging_module"

    def test_ask_user(self) -> None:
        text = '{"tool": "ask_user", "args": {"question": "Did the LED come on?"}}'
        result = parse_action(text)
        assert result["tool"] == "ask_user"
        assert "LED" in result["args"]["question"]

    def test_whitespace_handling(self) -> None:
        text = '  \n  {"tool": "escalate", "args": {}}  \n  '
        result = parse_action(text)
        assert result["tool"] == "escalate"

    def test_code_fence_without_json_label(self) -> None:
        text = '```\n{"tool": "run_diagnostic", "args": {"probe": "thermal_log"}}\n```'
        result = parse_action(text)
        assert result["tool"] == "run_diagnostic"
        assert result["args"]["probe"] == "thermal_log"


class TestValidateAction:
    """Tests for the validate_action function."""

    def test_valid_diagnostic(self) -> None:
        action = {"tool": "run_diagnostic", "args": {"probe": "power_log"}}
        assert validate_action(action) == action

    def test_invalid_tool_escalates(self) -> None:
        action = {"tool": "invalid_tool", "args": {}}
        result = validate_action(action)
        assert result["tool"] == "escalate"

    def test_invalid_probe_fuzzy_match(self) -> None:
        action = {"tool": "run_diagnostic", "args": {"probe": "power"}}
        result = validate_action(action)
        assert result["tool"] == "run_diagnostic"
        assert result["args"]["probe"] == "power_log"

    def test_completely_invalid_probe_fallback(self) -> None:
        action = {"tool": "run_diagnostic", "args": {"probe": "nonexistent"}}
        result = validate_action(action)
        assert result["args"]["probe"] == "power_log"

    def test_invalid_classification_escalates(self) -> None:
        action = {"tool": "classify", "args": {"label": "not_real"}}
        result = validate_action(action)
        assert result["tool"] == "escalate"

    def test_invalid_fix_escalates(self) -> None:
        action = {"tool": "apply_fix", "args": {"fix": "not_real"}}
        result = validate_action(action)
        assert result["tool"] == "escalate"

    def test_empty_question_escalates(self) -> None:
        action = {"tool": "ask_user", "args": {"question": ""}}
        result = validate_action(action)
        assert result["tool"] == "escalate"

    def test_all_valid_probes(self) -> None:
        for probe in VALID_PROBES:
            action = {"tool": "run_diagnostic", "args": {"probe": probe}}
            assert validate_action(action)["args"]["probe"] == probe

    def test_all_valid_classifications(self) -> None:
        for label in VALID_CLASSIFICATIONS:
            action = {"tool": "classify", "args": {"label": label}}
            result = validate_action(action)
            assert result["tool"] == "classify"

    def test_all_valid_fixes(self) -> None:
        for fix in VALID_FIXES:
            action = {"tool": "apply_fix", "args": {"fix": fix}}
            result = validate_action(action)
            assert result["tool"] == "apply_fix"

    def test_escalate_passthrough(self) -> None:
        action = {"tool": "escalate", "args": {}}
        assert validate_action(action) == action


class TestBuildUserPrompt:
    """Tests for the build_user_prompt function."""

    def _make_observation(self, **overrides: object) -> dict:
        base = {
            "ticket": {
                "ticket_id": "TKT-TEST",
                "user_report": "Test report",
                "device_model": "AR-Glass v2",
                "firmware_version": "2.5.0",
                "reported_at": "2026-04-08T00:00:00Z",
            },
            "tool_log": [],
            "steps_remaining": 10,
            "classification_committed": None,
            "fix_committed": None,
        }
        base.update(overrides)
        return base

    def test_basic_prompt_structure(self) -> None:
        obs = self._make_observation()
        prompt = build_user_prompt(1, obs, None)
        assert "Step: 1" in prompt
        assert "TKT-TEST" in prompt
        assert "Test report" in prompt
        assert "Steps remaining: 10" in prompt

    def test_includes_tool_log(self) -> None:
        obs = self._make_observation(tool_log=[
            {"step": 1, "tool": "run_diagnostic", "args": {"probe": "power_log"}, "result": {"data": "test"}},
        ])
        prompt = build_user_prompt(2, obs, None)
        assert "power_log" in prompt
        assert "step 1" in prompt

    def test_shows_classification_committed(self) -> None:
        obs = self._make_observation(classification_committed="thermal_throttling")
        prompt = build_user_prompt(3, obs, None)
        assert "thermal_throttling" in prompt

    def test_empty_tool_log(self) -> None:
        obs = self._make_observation()
        prompt = build_user_prompt(1, obs, None)
        assert "(none yet)" in prompt


class TestModelsValidation:
    """Tests for Pydantic model validation."""

    def test_triage_action_valid(self) -> None:
        from server.models import TriageAction
        action = TriageAction(tool="run_diagnostic", args={"probe": "power_log"})
        assert action.tool == "run_diagnostic"

    def test_triage_action_invalid_tool(self) -> None:
        from server.models import TriageAction
        with pytest.raises(Exception):
            TriageAction(tool="bad_tool", args={})

    def test_triage_action_bad_probe_type(self) -> None:
        from server.models import TriageAction
        with pytest.raises(Exception):
            TriageAction(tool="run_diagnostic", args={"probe": 123})

    def test_ticket_empty_id_fails(self) -> None:
        from server.models import Ticket
        with pytest.raises(Exception):
            Ticket(ticket_id="  ", user_report="test", device_model="v2",
                   firmware_version="1.0", reported_at="2026-01-01")

    def test_step_result_reward_bounds(self) -> None:
        from server.models import StepResult, TriageObservation, Ticket
        ticket = Ticket(ticket_id="T1", user_report="test", device_model="v2",
                        firmware_version="1.0", reported_at="2026-01-01")
        obs = TriageObservation(ticket=ticket, diagnostics_available=["power_log"], steps_remaining=10)
        with pytest.raises(Exception):
            StepResult(observation=obs, reward=5.0, done=False)

    def test_reset_request_blank_task_id_fails(self) -> None:
        from server.models import ResetRequest
        with pytest.raises(Exception):
            ResetRequest(task_id="  ")

    def test_reset_request_none_task_id_ok(self) -> None:
        from server.models import ResetRequest
        req = ResetRequest(task_id=None)
        assert req.task_id is None

    def test_env_state_negative_steps_fails(self) -> None:
        from server.models import EnvState
        with pytest.raises(Exception):
            EnvState(task_id="test", step_count=-1, max_steps=12,
                     total_reward=0, history=[], terminated=False)
