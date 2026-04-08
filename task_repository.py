"""Extended task definitions for the AR glasses support benchmark."""

from __future__ import annotations

from typing import Any

from server.tasks import BUILTIN_TASKS, BUILTIN_TASK_ORDER


BLUETOOTH_SIMPLE: dict[str, Any] = {
    "task_id": "easy_bluetooth_failure",
    "difficulty": "easy",
    "ticket": {
        "ticket_id": "TKT-2001",
        "user_report": (
            "My AR glasses won't pair with my phone anymore. I've tried "
            "restarting both devices. It was working fine yesterday. The "
            "glasses are about 3 months old."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.0",
        "reported_at": "2026-04-08T14:00:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_percent_now": 72,
            "charging_ic_status": "OK",
            "charge_cycles_total": 65,
        },
        "thermal_log": {
            "max_temp_24h": 33.0,
            "mean_temp_24h": 30.5,
            "throttle_events_24h": 0,
        },
        "display_log": {
            "backlight_hours": 480,
            "dead_pixels": 0,
            "flicker_events_24h": 0,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "system_ui", "cpu": 2.5},
                {"name": "sensor_svc", "cpu": 0.9},
            ],
            "unknown_processes": [],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 12,
            "pairing_failures_24h": 12,
            "last_successful_pair": "2026-04-07T09:00:00Z",
            "bt_stack_version": "5.2",
            "error_code": "AUTH_TIMEOUT",
        },
    },
    "simulated_user_responses": {
        "default": "I just want it to connect to my phone again.",
        "phone": "It's an iPhone 15, worked fine before.",
        "restart": "Yes, I restarted both devices multiple times.",
    },
    "correct_classification": "bluetooth_pairing_failure",
    "correct_fix": "reset_bluetooth_stack",
    "min_diagnostics_required": 1,
    "relevant_probes": ["bluetooth_log"],
    "misleading": False,
}


FIRMWARE_REGRESSION: dict[str, Any] = {
    "task_id": "medium_firmware_regression",
    "difficulty": "medium",
    "ticket": {
        "ticket_id": "TKT-2002",
        "user_report": (
            "After the latest firmware update, my glasses randomly freeze "
            "for 2-3 seconds every few minutes. The screen goes black briefly "
            "and then comes back. Never happened before the update. I'm a "
            "developer and I'm sure this is a firmware issue."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.1",
        "reported_at": "2026-04-08T15:30:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_percent_now": 55,
            "charging_ic_status": "OK",
            "charge_cycles_total": 200,
            "battery_health_pct": 94,
        },
        "thermal_log": {
            "max_temp_24h": 35.2,
            "mean_temp_24h": 32.1,
            "throttle_events_24h": 0,
        },
        "display_log": {
            "backlight_hours": 2400,
            "dead_pixels": 0,
            "flicker_events_24h": 0,
            "blackout_events_24h": 18,
            "blackout_duration_avg_ms": 2200,
            "blackout_correlation": "firmware_watchdog_restart",
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "system_ui", "cpu": 4.8},
                {"name": "fw_watchdog", "cpu": 8.2},
                {"name": "sensor_svc", "cpu": 1.1},
            ],
            "unknown_processes": [],
            "watchdog_restarts_24h": 18,
            "crash_log": "firmware_watchdog: display_compositor timeout at 0x4A2F",
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 1,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "It started right after the 2.5.1 update.",
        "update": "Yes, it was fine on 2.5.0. This only started with 2.5.1.",
        "freeze": "About every 3-5 minutes, screen goes black for 2 seconds.",
    },
    "correct_classification": "firmware_bug",
    "correct_fix": "firmware_rollback",
    "min_diagnostics_required": 2,
    "relevant_probes": ["display_log", "process_log"],
    "misleading": False,
}


DISPLAY_DEGRADATION: dict[str, Any] = {
    "task_id": "medium_display_degradation",
    "difficulty": "medium",
    "ticket": {
        "ticket_id": "TKT-2003",
        "user_report": (
            "There's a cluster of dead pixels in the upper-right corner of "
            "my display. It's been getting worse over the past week. It started "
            "as 2-3 pixels, now it's a visible patch. Glasses are 8 months old."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.4.1",
        "reported_at": "2026-04-08T16:45:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_percent_now": 80,
            "charging_ic_status": "OK",
            "charge_cycles_total": 180,
        },
        "thermal_log": {
            "max_temp_24h": 34.0,
            "mean_temp_24h": 31.0,
            "throttle_events_24h": 0,
        },
        "display_log": {
            "backlight_hours": 3200,
            "dead_pixels": 47,
            "dead_pixel_cluster": "upper_right_quadrant",
            "pixel_degradation_rate": "accelerating",
            "flicker_events_24h": 0,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "system_ui", "cpu": 2.0},
                {"name": "sensor_svc", "cpu": 0.7},
            ],
            "unknown_processes": [],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 2,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "The dead pixel patch is definitely growing.",
        "visible": "Yes, it's very noticeable now, especially on light backgrounds.",
        "drop": "No, I haven't dropped them or anything.",
    },
    "correct_classification": "display_panel_degradation",
    "correct_fix": "rma_display_panel",
    "min_diagnostics_required": 1,
    "relevant_probes": ["display_log"],
    "misleading": False,
}


SIDELOADED_APP_THERMAL: dict[str, Any] = {
    "task_id": "hard_sideload_thermal",
    "difficulty": "hard",
    "ticket": {
        "ticket_id": "TKT-2004",
        "user_report": (
            "My glasses are overheating and I think the display is failing. "
            "The screen flickers constantly and the frames get burning hot. "
            "This must be a hardware defect. The display is probably "
            "short-circuiting and causing the heat. I need a replacement for both "
            "the display and the thermal management unit."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.0",
        "reported_at": "2026-04-08T17:00:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_percent_now": 22,
            "charging_ic_status": "OK",
            "charge_cycles_total": 120,
            "battery_health_pct": 96,
            "drain_rate_mw_idle": 3800,
            "drain_rate_mw_normal": 420,
        },
        "thermal_log": {
            "max_temp_24h": 52.3,
            "mean_temp_24h": 42.8,
            "throttle_events_24h": 45,
            "throttle_trigger": "cpu_thermal_zone",
            "correlation_with_outdoor": 0.12,
        },
        "display_log": {
            "backlight_hours": 1100,
            "dead_pixels": 0,
            "flicker_events_24h": 38,
            "flicker_events_during_throttle": 38,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "com.sideload.neuralmapper", "cpu": 89.2},
                {"name": "system_ui", "cpu": 3.1},
                {"name": "sensor_svc", "cpu": 1.0},
            ],
            "unknown_processes": [
                {
                    "name": "com.sideload.neuralmapper",
                    "installed_at": "2026-04-02T00:00:00Z",
                    "source": "user_sideload",
                    "permissions": ["camera", "gpu", "network", "background_exec"],
                }
            ],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 0,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "It's clearly a hardware problem. Just replace the device.",
        "app": "I have a neural mapping app but that's irrelevant to hardware overheating.",
        "install": "I installed NeuralMapper from a developer forum. It does 3D scanning.",
        "background": "I don't monitor what runs in the background. That's the OS's job.",
    },
    "correct_classification": "rogue_background_process",
    "correct_fix": "user_education_uninstall_app",
    "min_diagnostics_required": 2,
    "relevant_probes": ["thermal_log", "process_log"],
    "misleading": True,
}


MULTI_SYMPTOM_REDHERRING: dict[str, Any] = {
    "task_id": "hard_multi_symptom_redherring",
    "difficulty": "hard",
    "ticket": {
        "ticket_id": "TKT-2005",
        "user_report": (
            "Everything is broken! Battery drains fast, display flickers, "
            "bluetooth keeps disconnecting, and it gets hot. I think the "
            "main board is fried. This is definitely a manufacturing defect "
            "and I want a full replacement."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.1",
        "reported_at": "2026-04-08T18:00:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_percent_now": 31,
            "charging_ic_status": "OK",
            "charge_cycles_total": 95,
            "battery_health_pct": 98,
            "drain_rate_mw_idle": 5100,
            "drain_rate_mw_normal": 430,
        },
        "thermal_log": {
            "max_temp_24h": 48.5,
            "mean_temp_24h": 40.2,
            "throttle_events_24h": 22,
            "throttle_trigger": "cpu_thermal_zone",
        },
        "display_log": {
            "backlight_hours": 700,
            "dead_pixels": 0,
            "flicker_events_24h": 22,
            "flicker_events_during_throttle": 22,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "com.sideload.arstream", "cpu": 72.1},
                {"name": "com.sideload.arstream.renderer", "cpu": 15.3},
                {"name": "system_ui", "cpu": 2.8},
            ],
            "unknown_processes": [
                {
                    "name": "com.sideload.arstream",
                    "installed_at": "2026-04-05T00:00:00Z",
                    "source": "user_sideload",
                    "permissions": [
                        "camera",
                        "gpu",
                        "network",
                        "background_exec",
                        "bluetooth",
                    ],
                }
            ],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 8,
            "pairing_failures_24h": 5,
            "note": "BT disconnects correlate with CPU thermal throttle events",
        },
    },
    "simulated_user_responses": {
        "default": "Everything is broken. It's obviously a hardware defect.",
        "app": "I have this AR streaming app but it's from a reputable developer.",
        "install": "I installed ARStream about 3 days ago for live streaming my POV.",
        "bluetooth": "Bluetooth keeps dropping, especially when the device is hot.",
    },
    "correct_classification": "rogue_background_process",
    "correct_fix": "user_education_uninstall_app",
    "min_diagnostics_required": 3,
    "relevant_probes": ["power_log", "process_log", "thermal_log"],
    "misleading": True,
}


REAL_HARDWARE_WITH_NOISE: dict[str, Any] = {
    "task_id": "hard_real_hardware_noise",
    "difficulty": "hard",
    "ticket": {
        "ticket_id": "TKT-2006",
        "user_report": (
            "My glasses keep dying at 40% battery. I think it's because of "
            "an app I installed, so I already uninstalled everything. But it "
            "still dies at 40%. Maybe it's the cold weather? I've been using "
            "them outside a lot."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.0",
        "reported_at": "2026-04-08T19:30:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_percent_now": 42,
            "charging_ic_status": "FAULT_CODE_0x87",
            "charge_cycles_total": 450,
            "battery_health_pct": 61,
            "drain_rate_mw_idle": 420,
            "drain_rate_mw_normal": 440,
            "sudden_shutdown_events_7d": 8,
            "shutdown_battery_level_avg": 39,
        },
        "thermal_log": {
            "max_temp_24h": 30.5,
            "mean_temp_24h": 28.0,
            "throttle_events_24h": 0,
        },
        "display_log": {
            "backlight_hours": 4500,
            "dead_pixels": 2,
            "flicker_events_24h": 0,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "system_ui", "cpu": 2.0},
                {"name": "sensor_svc", "cpu": 0.8},
            ],
            "unknown_processes": [],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 1,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "I uninstalled all my apps already. It still dies at 40%.",
        "cold": "I use them outside a lot but it happens indoors too.",
        "age": "I've had them over a year. Battery might be old?",
    },
    "correct_classification": "charging_hardware_fault",
    "correct_fix": "rma_charging_module",
    "min_diagnostics_required": 1,
    "relevant_probes": ["power_log"],
    "misleading": True,
}


FALSE_ALARM: dict[str, Any] = {
    "task_id": "easy_false_alarm",
    "difficulty": "easy",
    "ticket": {
        "ticket_id": "TKT-2007",
        "user_report": (
            "I just got my AR glasses and the battery went from 100% to 85% "
            "in the first hour of use. That seems way too fast. Is the battery "
            "defective? I want to return them if so."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.0",
        "reported_at": "2026-04-08T20:00:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_percent_now": 85,
            "charging_ic_status": "OK",
            "charge_cycles_total": 1,
            "battery_health_pct": 100,
            "drain_rate_mw_idle": 380,
            "drain_rate_mw_normal": 440,
            "note": "Initial setup and calibration increases power usage",
        },
        "thermal_log": {
            "max_temp_24h": 34.0,
            "mean_temp_24h": 31.0,
            "throttle_events_24h": 0,
        },
        "display_log": {
            "backlight_hours": 1,
            "dead_pixels": 0,
            "flicker_events_24h": 0,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "system_ui", "cpu": 5.2},
                {"name": "initial_setup", "cpu": 12.0},
                {"name": "sensor_calibration", "cpu": 8.5},
            ],
            "unknown_processes": [],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 1,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "Is 15% in an hour normal? That seems bad.",
        "new": "Just got them today. First charge.",
        "setup": "I was going through the initial setup and calibration.",
    },
    "correct_classification": "user_software_issue",
    "correct_fix": "no_action_needed",
    "min_diagnostics_required": 1,
    "relevant_probes": ["power_log"],
    "misleading": False,
}


THERMAL_FIRMWARE_INTERACTION: dict[str, Any] = {
    "task_id": "hard_thermal_firmware",
    "difficulty": "hard",
    "ticket": {
        "ticket_id": "TKT-2008",
        "user_report": (
            "After the 2.5.1 firmware update, my glasses overheat even indoors. "
            "They never had thermal issues before. The display dims automatically "
            "and sometimes the tracking gets laggy. I think the update broke "
            "the thermal management. Other people on the forum have the same issue."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.1",
        "reported_at": "2026-04-08T21:00:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_percent_now": 60,
            "charging_ic_status": "OK",
            "charge_cycles_total": 160,
            "battery_health_pct": 92,
        },
        "thermal_log": {
            "max_temp_24h": 44.2,
            "mean_temp_24h": 39.5,
            "throttle_events_24h": 28,
            "throttle_trigger": "cpu_thermal_zone",
            "correlation_with_outdoor": 0.08,
            "thermal_policy_version": "2.5.1-aggressive",
            "note": "Thermal limits lowered in fw 2.5.1, same workload now triggers throttling",
        },
        "display_log": {
            "backlight_hours": 2100,
            "dead_pixels": 0,
            "flicker_events_24h": 5,
            "flicker_events_during_throttle": 5,
            "auto_dim_events_24h": 28,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "system_ui", "cpu": 6.2},
                {"name": "tracking_svc", "cpu": 4.8},
                {"name": "sensor_svc", "cpu": 1.5},
            ],
            "unknown_processes": [],
            "note": "CPU usage normal, thermal limits reduced in 2.5.1 firmware",
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 2,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "It started right after the 2.5.1 update. Never overheated before.",
        "update": "The 2.5.1 update was about a week ago. Problems started immediately.",
        "indoor": "Yes, it overheats even indoors in air conditioning.",
    },
    "correct_classification": "firmware_bug",
    "correct_fix": "firmware_rollback",
    "min_diagnostics_required": 2,
    "relevant_probes": ["thermal_log", "process_log"],
    "misleading": False,
}


EXTENDED_TASKS: dict[str, dict[str, Any]] = {
    t["task_id"]: t
    for t in [
        BLUETOOTH_SIMPLE,
        FIRMWARE_REGRESSION,
        DISPLAY_DEGRADATION,
        SIDELOADED_APP_THERMAL,
        MULTI_SYMPTOM_REDHERRING,
        REAL_HARDWARE_WITH_NOISE,
        FALSE_ALARM,
        THERMAL_FIRMWARE_INTERACTION,
    ]
}

EXTENDED_TASK_ORDER: list[str] = [
    "easy_bluetooth_failure",
    "easy_false_alarm",
    "medium_firmware_regression",
    "medium_display_degradation",
    "hard_sideload_thermal",
    "hard_multi_symptom_redherring",
    "hard_real_hardware_noise",
    "hard_thermal_firmware",
]

ALL_TASKS: dict[str, dict[str, Any]] = {**BUILTIN_TASKS, **EXTENDED_TASKS}
ALL_TASK_ORDER: list[str] = [*BUILTIN_TASK_ORDER, *EXTENDED_TASK_ORDER]


def get_task(task_id: str) -> dict[str, Any]:
    """Get a task by ID from the full repository."""
    if task_id not in ALL_TASKS:
        raise KeyError(
            f"Unknown task_id: {task_id}. Available: {sorted(ALL_TASKS.keys())}"
        )
    return ALL_TASKS[task_id]


def list_tasks(difficulty: str | None = None) -> list[dict[str, str]]:
    """List available tasks, optionally filtered by difficulty."""
    tasks = []
    for tid, t in sorted(ALL_TASKS.items()):
        if difficulty and t["difficulty"] != difficulty:
            continue
        tasks.append(
            {
                "task_id": tid,
                "difficulty": t["difficulty"],
                "ticket_id": t["ticket"]["ticket_id"],
                "misleading": str(t.get("misleading", False)),
            }
        )
    return tasks
