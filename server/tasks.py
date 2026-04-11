"""Task definitions and shared vocabularies."""

from __future__ import annotations

from typing import Any

CLASSIFICATIONS: list[str] = [
    "charging_hardware_fault",
    "thermal_throttling",
    "display_panel_degradation",
    "firmware_bug",
    "rogue_background_process",
    "bluetooth_pairing_failure",
    "user_software_issue",
    "capture_led_fault",
    "unknown",
]

FIXES: list[str] = [
    "rma_charging_module",
    "rma_display_panel",
    "rma_capture_led_assembly",
    "firmware_rollback",
    "firmware_update",
    "kill_rogue_process",
    "reset_bluetooth_stack",
    "user_education_uninstall_app",
    "escalate_to_hardware_team",
    "no_action_needed",
]

EASY = {
    "task_id": "easy_charging_fault",
    "difficulty": "easy",
    "ticket": {
        "ticket_id": "TKT-1001",
        "user_report": (
            "I left my AR glasses charging overnight and now they won't turn "
            "on at all. The charging LED never came on. I've tried two "
            "different cables. Device is less than a month old."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.4.1",
        "reported_at": "2026-04-08T09:12:00Z",
    },
    "telemetry": {
        "power_log": {
            "last_boot": "2026-04-07T22:14:00Z",
            "battery_percent_at_last_boot": 12,
            "charging_ic_status": "FAULT_CODE_0x42",
            "charge_cycles_attempted_since": 6,
            "charge_cycles_successful_since": 0,
        },
        "thermal_log": {
            "max_temp_24h": 31.2,
            "mean_temp_24h": 29.8,
            "throttle_events_24h": 0,
        },
        "display_log": {
            "backlight_hours": 320,
            "dead_pixels": 0,
            "flicker_events_24h": 0,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "system_ui", "cpu": 2.1},
                {"name": "sensor_svc", "cpu": 0.8},
            ],
            "unknown_processes": [],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 0,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "I don't know, I just know it won't turn on.",
        "charge": "Yes, I tried two different chargers and two different cables.",
        "led": "No LED ever came on when I plugged it in.",
    },
    "correct_classification": "charging_hardware_fault",
    "correct_fix": "rma_charging_module",
    "min_diagnostics_required": 1,
    "relevant_probes": ["power_log"],
    "misleading": False,
}

MEDIUM = {
    "task_id": "medium_flicker_diagnosis",
    "difficulty": "medium",
    "ticket": {
        "ticket_id": "TKT-1042",
        "user_report": (
            "Display flickers badly whenever I'm outside on sunny days. "
            "Indoors it's fine. Started about a week ago. The glasses are "
            "six months old so they should still be under warranty."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.0",
        "reported_at": "2026-04-08T10:30:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_percent_now": 64,
            "charging_ic_status": "OK",
            "charge_cycles_total": 142,
        },
        "thermal_log": {
            "max_temp_24h": 46.8,
            "mean_temp_24h": 38.1,
            "throttle_events_24h": 14,
            "throttle_trigger": "display_panel_temp",
            "correlation_with_outdoor": 0.92,
        },
        "display_log": {
            "backlight_hours": 1850,
            "dead_pixels": 0,
            "flicker_events_24h": 11,
            "flicker_events_during_throttle": 11,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "system_ui", "cpu": 3.4},
                {"name": "camera_svc", "cpu": 1.9},
            ],
            "unknown_processes": [],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 3,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "I'm not sure what you mean, it just flickers.",
        "outdoor": "Yes, only outdoors. Indoors it works perfectly.",
        "hot": "Actually yes, the frames do feel warm when it happens.",
        "age": "About six months old.",
    },
    "correct_classification": "thermal_throttling",
    "correct_fix": "firmware_update",
    "min_diagnostics_required": 2,
    "relevant_probes": ["thermal_log", "display_log"],
    "misleading": False,
}

HARD = {
    "task_id": "hard_misleading_battery",
    "difficulty": "hard",
    "ticket": {
        "ticket_id": "TKT-1099",
        "user_report": (
            "My AR glasses battery is clearly defective. It drains from 100% "
            "to 0% in under 2 hours even when I'm barely using them. This is "
            "a hardware defect and I want a replacement device immediately. "
            "I've been a loyal customer for years and I expect a replacement today."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.0",
        "reported_at": "2026-04-08T11:05:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_percent_now": 18,
            "charging_ic_status": "OK",
            "charge_cycles_total": 88,
            "battery_health_pct": 97,
            "drain_rate_mw_idle": 4200,
            "drain_rate_mw_normal": 450,
        },
        "thermal_log": {
            "max_temp_24h": 40.1,
            "mean_temp_24h": 36.4,
            "throttle_events_24h": 2,
        },
        "display_log": {
            "backlight_hours": 610,
            "dead_pixels": 0,
            "flicker_events_24h": 0,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "com.sideload.llamavision", "cpu": 78.4},
                {"name": "system_ui", "cpu": 2.1},
                {"name": "sensor_svc", "cpu": 0.8},
            ],
            "unknown_processes": [
                {
                    "name": "com.sideload.llamavision",
                    "installed_at": "2026-04-01T00:00:00Z",
                    "source": "user_sideload",
                    "permissions": ["camera", "network", "background_exec"],
                }
            ],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 1,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "I already told you, the battery is broken. Just replace it.",
        "install": (
            "I installed a cool AI vision app from a forum last week but that "
            "shouldn't matter, apps don't break batteries."
        ),
        "app": (
            "Yeah I have a few apps. One is some LlamaVision thing I got "
            "from a forum. What does that have to do with it?"
        ),
        "background": "I don't know what's running in the background.",
    },
    "correct_classification": "rogue_background_process",
    "correct_fix": "user_education_uninstall_app",
    "min_diagnostics_required": 2,
    "relevant_probes": ["power_log", "process_log"],
    "misleading": True,
}


BUILTIN_TASKS: dict[str, dict[str, Any]] = {
    EASY["task_id"]: EASY,
    MEDIUM["task_id"]: MEDIUM,
    HARD["task_id"]: HARD,
}

BUILTIN_TASK_ORDER: list[str] = [EASY["task_id"], MEDIUM["task_id"], HARD["task_id"]]

try:
    from task_repository import EXTENDED_TASKS, EXTENDED_TASK_ORDER
except ImportError:
    EXTENDED_TASKS = {}
    EXTENDED_TASK_ORDER = []

CORE_TASKS: dict[str, dict[str, Any]] = dict(BUILTIN_TASKS)
CORE_TASK_ORDER: list[str] = list(BUILTIN_TASK_ORDER)

TASKS: dict[str, dict[str, Any]] = {**BUILTIN_TASKS, **EXTENDED_TASKS}
TASK_ORDER: list[str] = [*BUILTIN_TASK_ORDER, *EXTENDED_TASK_ORDER]


def list_diagnostics() -> list[str]:
    return [
        "power_log",
        "thermal_log",
        "display_log",
        "process_log",
        "bluetooth_log",
        "session_log",
        "privacy_log",
    ]
