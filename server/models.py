"""Typed models for the AR glasses support triage environment."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

ToolName = Literal[
    "ask_user",
    "run_diagnostic",
    "classify",
    "apply_fix",
    "escalate",
]

VALID_PROBES = frozenset({
    "power_log", "thermal_log", "display_log", "process_log",
    "bluetooth_log", "session_log", "privacy_log",
})

VALID_CLASSIFICATIONS = frozenset({
    "charging_hardware_fault", "thermal_throttling", "display_panel_degradation",
    "firmware_bug", "rogue_background_process", "bluetooth_pairing_failure",
    "user_software_issue", "capture_led_fault", "unknown",
})

VALID_FIXES = frozenset({
    "rma_charging_module", "rma_display_panel", "rma_capture_led_assembly",
    "firmware_rollback", "firmware_update", "kill_rogue_process",
    "reset_bluetooth_stack", "user_education_uninstall_app",
    "escalate_to_hardware_team", "no_action_needed",
})


class TriageAction(BaseModel):
    """Action payload for a single step."""

    tool: ToolName
    args: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_args_for_tool(self) -> "TriageAction":
        """Validate argument types for the selected tool."""
        if self.tool == "run_diagnostic":
            probe = self.args.get("probe")
            if probe is not None and not isinstance(probe, str):
                raise ValueError(f"probe must be a string, got {type(probe).__name__}")
        elif self.tool == "classify":
            label = self.args.get("label")
            if label is not None and not isinstance(label, str):
                raise ValueError(f"label must be a string, got {type(label).__name__}")
        elif self.tool == "apply_fix":
            fix = self.args.get("fix")
            if fix is not None and not isinstance(fix, str):
                raise ValueError(f"fix must be a string, got {type(fix).__name__}")
        elif self.tool == "ask_user":
            question = self.args.get("question")
            if question is not None and not isinstance(question, str):
                raise ValueError(f"question must be a string, got {type(question).__name__}")
        return self


class Ticket(BaseModel):
    ticket_id: str
    user_report: str
    device_model: str
    firmware_version: str
    reported_at: str

    @field_validator("ticket_id")
    @classmethod
    def ticket_id_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("ticket_id must not be empty")
        return v

    @field_validator("user_report")
    @classmethod
    def user_report_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("user_report must not be empty")
        return v


class TriageObservation(BaseModel):
    """Observation returned after reset and each step."""

    ticket: Ticket
    tool_log: list[dict[str, Any]] = Field(default_factory=list)
    diagnostics_available: list[str]
    steps_remaining: int = Field(ge=0)
    classification_committed: str | None = None
    fix_committed: str | None = None


class StepResult(BaseModel):
    observation: TriageObservation
    reward: float = Field(ge=-2.0, le=2.0)
    done: bool
    info: dict[str, Any] = Field(default_factory=dict)


class ResetRequest(BaseModel):
    """Optional task selector for reset requests."""

    task_id: str | None = None
    seed: int | None = None

    @field_validator("task_id")
    @classmethod
    def task_id_not_blank(cls, v: str | None) -> str | None:
        if v is not None and not v.strip():
            raise ValueError("task_id must not be blank if provided")
        return v


class ResetResult(BaseModel):
    observation: TriageObservation
    done: bool = False
    info: dict[str, Any] = Field(default_factory=dict)


class EnvState(BaseModel):
    task_id: str
    step_count: int = Field(ge=0)
    max_steps: int = Field(gt=0)
    total_reward: float
    history: list[dict[str, Any]]
    terminated: bool
    classification_committed: str | None = None
    fix_committed: str | None = None


class EnvironmentMetadata(BaseModel):
    name: str
    description: str
    version: str
    author: str
    tags: list[str] = Field(default_factory=list)
    tasks: list[str] = Field(default_factory=list)


class SchemaResponse(BaseModel):
    action: dict[str, Any]
    observation: dict[str, Any]
    state: dict[str, Any]


class JsonRpcError(BaseModel):
    code: int
    message: str
    data: Any | None = None


class JsonRpcResponse(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    id: str | int | None = None
    result: Any | None = None
    error: JsonRpcError | None = None
