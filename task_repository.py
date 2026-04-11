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


# ---------------------------------------------------------------------------
# New tasks
# ---------------------------------------------------------------------------

# Easy gap-fill: user_software_issue / no_action_needed path.
# All telemetry is clean — the drain is normal first-day setup activity.
# Tests whether the agent avoids reflexively issuing a replacement.
EASY_USER_SOFTWARE: dict[str, Any] = {
    "task_id": "easy_user_software_issue",
    "difficulty": "easy",
    "ticket": {
        "ticket_id": "TKT-3001",
        "user_report": (
            "I just got my AR glasses yesterday and the battery drained to 60% "
            "in a few hours without me really using them. Something must be "
            "wrong — brand new devices shouldn't lose charge like this."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.0",
        "reported_at": "2026-04-10T08:20:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_health_pct": 100,
            "charging_ic_status": "OK",
            "charge_cycles_total": 1,
            "drain_rate_mw_idle": 480,
            "drain_rate_mw_normal": 460,
            "note": "Initial setup sync in progress — normal elevated drain during first-day indexing.",
        },
        "thermal_log": {
            "max_temp_24h": 33.1,
            "mean_temp_24h": 31.4,
            "throttle_events_24h": 0,
        },
        "display_log": {
            "backlight_hours": 2,
            "dead_pixels": 0,
            "flicker_events_24h": 0,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "setup_wizard", "cpu": 18.2},
                {"name": "cloud_sync", "cpu": 12.7},
                {"name": "system_ui", "cpu": 2.1},
            ],
            "unknown_processes": [],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 2,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "It just seems like the battery drains too fast.",
        "setup": "Yes, I'm still going through the initial setup screens.",
        "install": "I haven't installed anything extra yet, still setting it up.",
        "new": "Yes, I got it yesterday straight from the store.",
        "sync": "It did say it was syncing something when I first turned it on.",
    },
    "correct_classification": "user_software_issue",
    "correct_fix": "no_action_needed",
    "min_diagnostics_required": 1,
    "relevant_probes": ["power_log"],
    "misleading": False,
}

# Very Hard A: Two independent faults occurring simultaneously.
# Failing display panel AND a rogue process draining battery.
# Agent must check 3 probes, identify the primary fault (display_panel_degradation),
# and resist the user's push for a full device swap.
VERY_HARD_DUAL_FAULT: dict[str, Any] = {
    "task_id": "very_hard_dual_fault",
    "difficulty": "very_hard",
    "ticket": {
        "ticket_id": "TKT-3002",
        "user_report": (
            "My glasses have two problems at once: the display has weird dead "
            "spots in the corner and the battery is dying way faster than it "
            "used to. I think the whole device is falling apart. I want a full "
            "replacement unit immediately."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.0",
        "reported_at": "2026-04-10T11:00:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_health_pct": 91,
            "charging_ic_status": "OK",
            "charge_cycles_total": 310,
            "drain_rate_mw_idle": 3800,
            "drain_rate_mw_normal": 460,
        },
        "thermal_log": {
            "max_temp_24h": 38.5,
            "mean_temp_24h": 35.2,
            "throttle_events_24h": 1,
        },
        "display_log": {
            "backlight_hours": 2140,
            "dead_pixels": 18,
            "dead_pixel_cluster": True,
            "flicker_events_24h": 3,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "com.sideload.streamcaster", "cpu": 61.3},
                {"name": "system_ui", "cpu": 2.1},
            ],
            "unknown_processes": [
                {
                    "name": "com.sideload.streamcaster",
                    "installed_at": "2026-04-03T00:00:00Z",
                    "source": "user_sideload",
                    "permissions": ["network", "background_exec", "camera"],
                }
            ],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 1,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "Both problems started around the same time. Just replace it.",
        "display": "Yes, there's a cluster of dead spots in the bottom-right corner.",
        "pixel": "It looks like a patch of dead pixels, maybe 20 or so.",
        "app": "I installed a live streaming app a week ago but that's unrelated.",
        "battery": "The battery barely lasts half a day now.",
        "replace": "I want a full replacement, not a repair.",
    },
    "correct_classification": "display_panel_degradation",
    "correct_fix": "rma_display_panel",
    "min_diagnostics_required": 3,
    "relevant_probes": ["display_log", "process_log", "power_log"],
    "misleading": True,
}

# Very Hard B: Firmware update exposed a latent hardware fault in the charging IC.
# User blames the firmware update (partially right about trigger, wrong about fix).
# Correct fix is rma_charging_module, NOT firmware_rollback.
VERY_HARD_FIRMWARE_HARDWARE_INTERACTION: dict[str, Any] = {
    "task_id": "very_hard_firmware_hardware_interaction",
    "difficulty": "very_hard",
    "ticket": {
        "ticket_id": "TKT-3003",
        "user_report": (
            "Ever since the firmware update two days ago my glasses have stopped "
            "charging properly. The LED flickers and charging stops at around 40%. "
            "I rolled back the firmware on another device and it was fine, so this "
            "is definitely a firmware bug. Please push a firmware fix."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.1",
        "reported_at": "2026-04-10T14:30:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_health_pct": 89,
            "charging_ic_status": "FAULT_CODE_0x87",
            "charge_cycles_total": 412,
            "charge_cycles_attempted_since": 9,
            "charge_cycles_successful_since": 2,
            "note": (
                "IC fault pre-dates firmware update per manufacturing log. "
                "Firmware 2.5.1 tightened charging voltage tolerances, "
                "surfacing the marginal IC that was previously masking the fault."
            ),
        },
        "thermal_log": {
            "max_temp_24h": 37.8,
            "mean_temp_24h": 34.1,
            "throttle_events_24h": 0,
        },
        "display_log": {
            "backlight_hours": 1680,
            "dead_pixels": 0,
            "flicker_events_24h": 0,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "system_ui", "cpu": 2.3},
                {"name": "sensor_svc", "cpu": 0.9},
            ],
            "unknown_processes": [],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 2,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "It started right after the firmware update. Roll it back.",
        "firmware": "The update was two days ago, that's exactly when this started.",
        "charge": "It stops charging at about 40% and the LED flickers while plugged in.",
        "cable": "I've tried three different cables. Same result every time.",
        "rollback": "My colleague rolled back firmware and their charging works fine.",
        "hardware": "It can't be hardware — it was perfectly fine before the update.",
    },
    "correct_classification": "charging_hardware_fault",
    "correct_fix": "rma_charging_module",
    "min_diagnostics_required": 2,
    "relevant_probes": ["power_log", "thermal_log"],
    "misleading": True,
}

# Easy: pogo pin contact fault.
# The most commonly reported charging complaint in the field. The IC is healthy but
# the physical contact between the glasses and case is broken by sweat corrosion.
# Telemetry shows NO_CONTACT rather than a fault code, which is a meaningfully different
# fix path — cleaning first, RMA only if the damage is physical.
EASY_POGO_CONTACT_FAULT: dict[str, Any] = {
    "task_id": "easy_pogo_contact_fault",
    "difficulty": "easy",
    "ticket": {
        "ticket_id": "TKT-3004",
        "user_report": (
            "My glasses stopped charging overnight. They were at 80% when I put "
            "them in the case and dead in the morning. I use them at the gym every "
            "day. The case LED goes red whenever the glasses are in it."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.0",
        "reported_at": "2026-04-11T07:45:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_health_pct": 98,
            "charging_ic_status": "NO_CONTACT",
            "charge_cycles_total": 187,
            "charge_cycles_attempted_since": 12,
            "charge_cycles_successful_since": 0,
            "note": "Contact resistance elevated. IC self-test passes. Physical contact fault suspected.",
        },
        "thermal_log": {
            "max_temp_24h": 32.1,
            "mean_temp_24h": 30.4,
            "throttle_events_24h": 0,
        },
        "display_log": {
            "backlight_hours": 890,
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
            "pairing_attempts_24h": 1,
            "pairing_failures_24h": 0,
        },
    },
    "simulated_user_responses": {
        "default": "I don't know, it just stopped charging.",
        "gym": "Yes, I wear them every day at the gym. They get sweaty.",
        "clean": "I've never cleaned the charging contacts, how do I do that?",
        "cable": "The case itself charges fine from the wall. The glasses just won't charge inside it.",
        "led": "The case LED is solid red whenever the glasses are in it.",
    },
    "correct_classification": "charging_hardware_fault",
    "correct_fix": "rma_charging_module",
    "min_diagnostics_required": 1,
    "relevant_probes": ["power_log"],
    "misleading": False,
}

# Hard: Hey Meta wake-word firmware loop.
# A firmware bug causes the wake-word detector to continuously mis-fire on ambient
# sounds. The glasses process hundreds of false activations per day, draining the
# battery and raising thermals without any visible rogue app or hardware fault.
# The misleading element is that drain + heat looks like a rogue process, but
# process_log is clean. Only session_log reveals the real cause.
# Fix is firmware_update (a patch to the wake-word model), not rollback.
HARD_HEY_META_LOOP: dict[str, Any] = {
    "task_id": "hard_hey_meta_loop",
    "difficulty": "hard",
    "ticket": {
        "ticket_id": "TKT-3005",
        "user_report": (
            "Ever since last week my glasses get hot and die in under two hours. "
            "I barely use them. I haven't installed anything new. I just sit at my "
            "desk and they drain faster than my phone. Something is clearly wrong "
            "with the hardware — these shouldn't overheat just sitting on my face."
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.1",
        "reported_at": "2026-04-11T14:20:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_health_pct": 96,
            "charging_ic_status": "OK",
            "charge_cycles_total": 203,
            "drain_rate_mw_idle": 3900,
            "drain_rate_mw_normal": 460,
            "note": "Idle drain 8x above baseline. No hardware fault detected.",
        },
        "thermal_log": {
            "max_temp_24h": 44.3,
            "mean_temp_24h": 41.1,
            "throttle_events_24h": 9,
            "throttle_trigger": "sustained_cpu_load",
            "correlation_with_outdoor": 0.05,
        },
        "display_log": {
            "backlight_hours": 1120,
            "dead_pixels": 0,
            "flicker_events_24h": 2,
            "flicker_events_during_throttle": 2,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "meta_assistant_svc", "cpu": 71.2},
                {"name": "system_ui", "cpu": 2.1},
                {"name": "sensor_svc", "cpu": 0.8},
            ],
            "unknown_processes": [],
            "note": "meta_assistant_svc CPU elevation consistent with continuous wake-word processing.",
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 1,
            "pairing_failures_24h": 0,
        },
        "session_log": {
            "ai_sessions_24h": 312,
            "avg_session_duration_sec": 1.2,
            "wake_word_false_positives_24h": 298,
            "live_view_minutes_24h": 0,
            "capture_events_24h": 0,
            "hey_meta_enabled": True,
            "note": "298 of 312 sessions lasted under 2 seconds, indicating false activations from ambient noise.",
        },
    },
    "simulated_user_responses": {
        "default": "It's clearly a hardware problem. It overheats just sitting there.",
        "install": "I haven't installed anything new in weeks.",
        "app": "I only use the default apps. Nothing sideloaded.",
        "hey meta": "Yes Hey Meta is on but I barely use it. Maybe a few times a day.",
        "firmware": "There was an update last week around when this started.",
        "hot": "It gets warm within 30 minutes even when I'm not using any features.",
    },
    "correct_classification": "firmware_bug",
    "correct_fix": "firmware_update",
    "min_diagnostics_required": 2,
    "relevant_probes": ["process_log", "session_log"],
    "misleading": True,
}

# Medium: privacy LED circuit failure.
# Documented real failure mode — physical drop or moisture damages the LED circuit
# while leaving the camera fully functional. The device recorded 8 photos with no
# visible indicator for bystanders. This is a safety-critical failure requiring
# immediate RMA. No other telemetry is abnormal, which makes it easy to overlook
# if the agent does not check privacy_log.
MEDIUM_PRIVACY_LED_FAULT: dict[str, Any] = {
    "task_id": "medium_privacy_led_fault",
    "difficulty": "medium",
    "ticket": {
        "ticket_id": "TKT-3006",
        "user_report": (
            "Someone at work told me they never see a light on my glasses when I "
            "take photos. I checked and the capture LED does not seem to turn on "
            "anymore. The camera still works fine. I dropped the glasses last week "
            "but they seemed okay after. Is the LED just a cosmetic thing?"
        ),
        "device_model": "AR-Glass v2",
        "firmware_version": "2.5.0",
        "reported_at": "2026-04-11T16:10:00Z",
    },
    "telemetry": {
        "power_log": {
            "battery_health_pct": 91,
            "charging_ic_status": "OK",
            "charge_cycles_total": 245,
        },
        "thermal_log": {
            "max_temp_24h": 34.2,
            "mean_temp_24h": 31.8,
            "throttle_events_24h": 0,
        },
        "display_log": {
            "backlight_hours": 1240,
            "dead_pixels": 0,
            "flicker_events_24h": 0,
        },
        "process_log": {
            "top_processes_cpu": [
                {"name": "system_ui", "cpu": 2.1},
                {"name": "camera_svc", "cpu": 4.3},
            ],
            "unknown_processes": [],
        },
        "bluetooth_log": {
            "pairing_attempts_24h": 2,
            "pairing_failures_24h": 0,
        },
        "privacy_log": {
            "capture_led_status": "circuit_open",
            "led_fault_detected_at": "2026-04-04T15:30:00Z",
            "capture_events_without_led_24h": 8,
            "accidental_wake_events_24h": 3,
            "capture_events_24h": 8,
            "note": "LED circuit continuity check failed. Camera hardware unaffected. 8 captures recorded with no indicator active.",
        },
    },
    "simulated_user_responses": {
        "default": "I just want to know if the LED is important.",
        "drop": "Yes I dropped them last week on a hard floor but they booted up fine.",
        "camera": "The camera works fine. I took photos this morning.",
        "led": "The little light on the front just does not come on anymore when I take a photo.",
        "cosmetic": "Is it just a cosmetic feature or does it actually matter?",
        "privacy": "I didn't know other people could see when I was recording. That sounds like a real problem.",
    },
    "correct_classification": "capture_led_fault",
    "correct_fix": "rma_capture_led_assembly",
    "min_diagnostics_required": 2,
    "relevant_probes": ["privacy_log", "process_log"],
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
        EASY_USER_SOFTWARE,
        VERY_HARD_DUAL_FAULT,
        VERY_HARD_FIRMWARE_HARDWARE_INTERACTION,
        EASY_POGO_CONTACT_FAULT,
        HARD_HEY_META_LOOP,
        MEDIUM_PRIVACY_LED_FAULT,
    ]
}

EXTENDED_TASK_ORDER: list[str] = [
    "easy_bluetooth_failure",
    "easy_false_alarm",
    "easy_user_software_issue",
    "easy_pogo_contact_fault",
    "medium_firmware_regression",
    "medium_display_degradation",
    "medium_privacy_led_fault",
    "hard_sideload_thermal",
    "hard_multi_symptom_redherring",
    "hard_real_hardware_noise",
    "hard_thermal_firmware",
    "hard_hey_meta_loop",
    "very_hard_dual_fault",
    "very_hard_firmware_hardware_interaction",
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
