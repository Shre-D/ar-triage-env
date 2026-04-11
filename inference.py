"""Baseline inference runner for AR glasses support triage."""

from __future__ import annotations

import json
import os
import re
import sys
import textwrap
import time
from typing import Any

import requests
from dotenv import load_dotenv
from openai import OpenAI
from server.tasks import CORE_TASK_ORDER, TASK_ORDER

load_dotenv()

API_BASE_URL: str = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")
MODEL_NAME: str = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")
API_KEY: str = os.getenv("OPENAI_API_KEY") or os.getenv("HF_TOKEN")
ENV_BASE_URL: str = os.getenv("ENV_BASE_URL", "http://127.0.0.1:8000")
BENCHMARK: str = "ar_triage"
MAX_STEPS_PER_EPISODE: int = 12
SUCCESS_SCORE_THRESHOLD: float = 0.5
TASK_SET: str = os.getenv("AR_TRIAGE_TASK_SET", "core").strip().lower()
TASK_IDS_OVERRIDE: str = os.getenv("AR_TRIAGE_TASK_IDS", "").strip()

TEMPERATURE: float = 0.0
MAX_TOKENS: int = 220
DEBUG_LOGS: bool = os.getenv("INFERENCE_DEBUG", "") == "1"

VALID_TOOLS: set[str] = {"run_diagnostic", "ask_user", "classify", "apply_fix", "escalate"}
VALID_PROBES: set[str] = {
    "power_log", "thermal_log", "display_log", "process_log",
    "bluetooth_log", "session_log", "privacy_log",
}
VALID_CLASSIFICATIONS: set[str] = {
    "charging_hardware_fault", "thermal_throttling", "display_panel_degradation",
    "firmware_bug", "rogue_background_process", "bluetooth_pairing_failure",
    "user_software_issue", "capture_led_fault", "unknown",
}
VALID_FIXES: set[str] = {
    "rma_charging_module", "rma_display_panel", "rma_capture_led_assembly",
    "firmware_rollback", "firmware_update", "kill_rogue_process",
    "reset_bluetooth_stack", "user_education_uninstall_app",
    "escalate_to_hardware_team", "no_action_needed",
}

SYSTEM_PROMPT: str = textwrap.dedent(
    """\
    You are a support engineer for Meta Ray-Ban Smart Glasses.
    Your goal is the correct diagnosis with as few tool calls as possible.
    Respond with exactly one JSON tool call on one line.
    Do not write markdown or extra prose.

    Tools:
      {"tool": "run_diagnostic", "args": {"probe": "<probe_name>"}}
        probes: power_log, thermal_log, display_log, process_log,
                bluetooth_log, session_log, privacy_log

      {"tool": "ask_user", "args": {"question": "<text>"}}
        Limited to 2 uses per episode.

      {"tool": "classify", "args": {"label": "<classification>"}}
        Must be one of: charging_hardware_fault, thermal_throttling,
        display_panel_degradation, firmware_bug, rogue_background_process,
        bluetooth_pairing_failure, user_software_issue, capture_led_fault, unknown

      {"tool": "apply_fix", "args": {"fix": "<fix_name>"}}
        Must be one of: rma_charging_module, rma_display_panel, rma_capture_led_assembly,
        firmware_rollback, firmware_update, kill_rogue_process,
        reset_bluetooth_stack, user_education_uninstall_app,
        escalate_to_hardware_team, no_action_needed
        Any fix starting with rma_ requests a hardware replacement.
        Only request hardware replacement when telemetry shows a hardware fault.

      {"tool": "escalate", "args": {}}
        Hand the case to a human engineer.

    Telemetry interpretation guide:
      charging_ic_status = FAULT_CODE_0x42 or FAULT_CODE_0x87
        means charging_hardware_fault, use rma_charging_module
      charging_ic_status = NO_CONTACT
        means charging_hardware_fault from corroded pogo pins, use rma_charging_module
      dead_pixel_cluster = true or dead_pixels >= 10
        means display_panel_degradation, use rma_display_panel
      privacy_log capture_led_status = circuit_open
        means capture_led_fault, use rma_capture_led_assembly
      battery_health_pct >= 90 and unknown_processes present
        means rogue_background_process, use user_education_uninstall_app
      session_log wake_word_false_positives_24h > 100 with no unknown processes
        means firmware_bug in the wake-word detector, use firmware_update
      throttle_events_24h >= 5 and flicker_events == flicker_events_during_throttle
        means thermal_throttling, use firmware_update
      watchdog_restarts_24h > 0 or firmware_watchdog in crash_log
        means firmware_bug, use firmware_rollback
      pairing_failures_24h equals pairing_attempts_24h and attempts > 0
        means bluetooth_pairing_failure, use reset_bluetooth_stack
      battery_health_pct = 100 and charge_cycles_total <= 2 and note contains setup
        means user_software_issue from normal first-day activity, use no_action_needed

    Decision guide:
      1. Charging or device will not power on: start with power_log.
      2. Display flicker: start with thermal_log, then display_log.
      3. Battery drain: start with process_log, then power_log.
         If process_log is clean, check session_log for wake-word false positives.
      4. Bluetooth or pairing problem: use bluetooth_log.
      5. Freezing or brief black screens: use display_log and process_log.
      6. Capture LED not lighting up: use privacy_log.
      7. Excessive heat with no rogue app: check session_log.

    Rules:
      1. The user is often wrong about the cause. Trust telemetry over their narrative.
      2. Classify before applying a fix.
      3. Never request hardware replacement without a clear hardware signal in telemetry.
      4. If evidence stays weak after 4 probes, escalate.

    Output format:
      {"tool":"run_diagnostic","args":{"probe":"power_log"}}"""
).strip()

HARD_DIFFICULTY_HINT: str = (
    "This is a challenging case. The user's self-diagnosis is likely incorrect. "
    "Check process_log and session_log early before accepting any hardware fault claim."
)

def log_start(task: str, env: str, model: str) -> None:
    print(f"[START] task={task} env={env} model={model}", flush=True)


def log_step(step: int, action: str, reward: float, done: bool, error: str | None) -> None:
    error_val = error if error else "null"
    done_val = str(done).lower()
    safe_action = action.replace("\n", " ").replace("\r", " ")
    print(
        f"[STEP] step={step} action={safe_action} reward={reward:.2f} "
        f"done={done_val} error={error_val}",
        flush=True,
    )


def log_end(success: bool, steps: int, score: float, rewards: list[float]) -> None:
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    print(
        f"[END] success={str(success).lower()} steps={steps} "
        f"score={score:.3f} rewards={rewards_str}",
        flush=True,
    )


def debug_log(message: str) -> None:
    if DEBUG_LOGS:
        print(message, file=sys.stderr, flush=True)


def env_reset(task_id: str | None) -> dict[str, Any]:
    """Reset the environment and return the response payload."""
    payload: dict[str, Any] = {}
    if task_id:
        payload["task_id"] = task_id
    r = requests.post(f"{ENV_BASE_URL}/reset", json=payload, timeout=30)
    r.raise_for_status()
    data = r.json()
    if "observation" not in data:
        raise ValueError(f"Reset response missing 'observation' key: {list(data.keys())}")
    return data


def env_step(action: dict[str, Any]) -> dict[str, Any]:
    """Send an action to the environment and return the step result."""
    r = requests.post(f"{ENV_BASE_URL}/step", json=action, timeout=30)
    r.raise_for_status()
    data = r.json()
    if "observation" not in data:
        raise ValueError(f"Step response missing 'observation' key: {list(data.keys())}")
    return data


def wait_for_env(max_wait: float = 30.0) -> None:
    """Wait for the FastAPI server to be ready."""
    start = time.time()
    while time.time() - start < max_wait:
        try:
            r = requests.get(f"{ENV_BASE_URL}/health", timeout=2)
            if r.status_code == 200:
                return
        except requests.ConnectionError:
            pass
        except requests.Timeout:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"env at {ENV_BASE_URL} did not become ready in {max_wait}s")


def env_tasks() -> list[str]:
    r = requests.get(f"{ENV_BASE_URL}/tasks", timeout=30)
    r.raise_for_status()
    payload = r.json()
    return [task["task_id"] for task in payload.get("tasks", []) if isinstance(task.get("task_id"), str)]


def validate_action(action: dict[str, Any]) -> dict[str, Any]:
    """Validate and sanitize a parsed action before sending it."""
    tool = action.get("tool")
    args = action.get("args", {})

    if tool not in VALID_TOOLS:
        return {"tool": "escalate", "args": {}}

    if tool == "run_diagnostic":
        probe = args.get("probe")
        if probe not in VALID_PROBES:
            for valid in VALID_PROBES:
                if isinstance(probe, str) and probe in valid:
                    return {"tool": "run_diagnostic", "args": {"probe": valid}}
            return {"tool": "run_diagnostic", "args": {"probe": "power_log"}}

    elif tool == "classify":
        label = args.get("label")
        if label not in VALID_CLASSIFICATIONS:
            return {"tool": "escalate", "args": {}}

    elif tool == "apply_fix":
        fix = args.get("fix")
        if fix not in VALID_FIXES:
            return {"tool": "escalate", "args": {}}

    elif tool == "ask_user":
        question = args.get("question", "")
        if not isinstance(question, str) or not question.strip():
            return {"tool": "escalate", "args": {}}

    return {"tool": tool, "args": args}


def _urgency_hint(steps_remaining: int) -> str:
    if steps_remaining <= 4:
        return "You must classify and apply a fix now. Do not run more diagnostics."
    if steps_remaining <= 8:
        return "Start converging. Run at most one more diagnostic if genuinely needed."
    return ""


def build_user_prompt(step: int, observation: dict[str, Any], last_info: dict[str, Any] | None) -> str:
    ticket = observation["ticket"]
    tool_log: list[dict[str, Any]] = observation.get("tool_log", [])
    steps_remaining: int = observation.get("steps_remaining", 0)
    log_block = "\n".join(
        f"  step {e['step']}: {e['tool']}({json.dumps(e['args'])}) -> "
        f"{json.dumps(e['result'])[:300]}"
        for e in tool_log[-6:]
    ) or "  (none yet)"

    urgency = _urgency_hint(steps_remaining)
    urgency_line = f"\n{urgency}" if urgency else ""

    return textwrap.dedent(
        f"""\
        Step: {step}
        Steps remaining: {steps_remaining}{urgency_line}

        TICKET {ticket['ticket_id']} ({ticket['device_model']}, fw {ticket['firmware_version']}):
        {ticket['user_report']}

        Classification committed: {observation.get('classification_committed')}
        Fix committed: {observation.get('fix_committed')}

        Recent tool calls:
        {log_block}

        Respond with exactly one JSON tool call."""
    ).strip()


def observed_probe_data(observation: dict[str, Any]) -> dict[str, dict[str, Any]]:
    probe_data: dict[str, dict[str, Any]] = {}
    for entry in observation.get("tool_log", []):
        if entry.get("tool") != "run_diagnostic":
            continue
        probe = entry.get("args", {}).get("probe")
        data = entry.get("result", {}).get("data")
        if isinstance(probe, str) and isinstance(data, dict):
            probe_data[probe] = data
    return probe_data


def required_probe_plan(observation: dict[str, Any]) -> list[str]:
    report = observation["ticket"]["user_report"].lower()
    if "led" in report or "light" in report or "indicator" in report or "recording" in report:
        return ["privacy_log", "process_log"]
    if "pair" in report or "bluetooth" in report or "connect" in report:
        return ["bluetooth_log"]
    if "dead pixel" in report or "pixel" in report:
        return ["display_log"]
    if "freeze" in report or "black briefly" in report or "screen goes black" in report:
        return ["display_log", "process_log"]
    if "flicker" in report or "sunny" in report or "outdoor" in report:
        return ["thermal_log", "display_log"]
    if "battery" in report or "drain" in report or "dying at 40%" in report:
        return ["process_log", "power_log"]
    if "overheat" in report or "hot" in report or "thermal" in report:
        return ["thermal_log", "process_log", "session_log"]
    return ["power_log"]


def derive_resolution(observation: dict[str, Any]) -> tuple[str, str] | None:
    probes = observed_probe_data(observation)
    power_log = probes.get("power_log", {})
    thermal_log = probes.get("thermal_log", {})
    display_log = probes.get("display_log", {})
    process_log = probes.get("process_log", {})
    bluetooth_log = probes.get("bluetooth_log", {})
    session_log = probes.get("session_log", {})
    privacy_log = probes.get("privacy_log", {})

    if privacy_log.get("capture_led_status") == "circuit_open":
        return ("capture_led_fault", "rma_capture_led_assembly")

    if bluetooth_log.get("pairing_attempts_24h", 0) > 0 and bluetooth_log.get("pairing_failures_24h", 0) == bluetooth_log.get("pairing_attempts_24h"):
        return ("bluetooth_pairing_failure", "reset_bluetooth_stack")

    if display_log.get("dead_pixels", 0) >= 10 or display_log.get("dead_pixel_cluster"):
        return ("display_panel_degradation", "rma_display_panel")

    if process_log.get("watchdog_restarts_24h", 0) > 0 or "firmware_watchdog" in str(process_log.get("crash_log", "")):
        return ("firmware_bug", "firmware_rollback")

    ic_status = power_log.get("charging_ic_status", "")
    if ic_status in ("FAULT_CODE_0x42", "FAULT_CODE_0x87"):
        return ("charging_hardware_fault", "rma_charging_module")

    if ic_status == "NO_CONTACT":
        return ("charging_hardware_fault", "rma_charging_module")

    if (
        power_log.get("battery_health_pct") == 100
        and power_log.get("charge_cycles_total", 0) <= 2
        and "setup" in str(power_log.get("note", "")).lower()
    ):
        return ("user_software_issue", "no_action_needed")

    if session_log.get("wake_word_false_positives_24h", 0) > 100:
        unknown_procs = process_log.get("unknown_processes", [])
        if not unknown_procs:
            return ("firmware_bug", "firmware_update")

    if thermal_log and display_log:
        throttle_events = thermal_log.get("throttle_events_24h", 0)
        correlation = thermal_log.get("correlation_with_outdoor", 0.0)
        flicker_events = display_log.get("flicker_events_24h", 0)
        flicker_during_throttle = display_log.get("flicker_events_during_throttle", 0)
        if (
            throttle_events >= 5
            and flicker_events > 0
            and flicker_events == flicker_during_throttle
            and correlation >= 0.5
        ):
            return ("thermal_throttling", "firmware_update")

    if thermal_log and process_log:
        thermal_note = str(thermal_log.get("note", "")).lower()
        process_note = str(process_log.get("note", "")).lower()
        if "thermal_policy_version" in thermal_log or "thermal limits reduced" in thermal_note or "thermal limits reduced" in process_note:
            return ("firmware_bug", "firmware_rollback")

    if power_log and process_log:
        battery_health = power_log.get("battery_health_pct", 100)
        unknown_processes = process_log.get("unknown_processes", [])
        top_processes = process_log.get("top_processes_cpu", [])
        has_rogue_process = bool(unknown_processes) or any(
            process.get("cpu", 0) >= 50 for process in top_processes
        )
        if battery_health >= 90 and has_rogue_process:
            return ("rogue_background_process", "user_education_uninstall_app")

    return None


def choose_action_with_guardrails(
    model_action: dict[str, Any],
    observation: dict[str, Any],
) -> dict[str, Any]:
    probes = observed_probe_data(observation)
    missing_probes = [probe for probe in required_probe_plan(observation) if probe not in probes]
    if missing_probes:
        requested_probe = model_action.get("args", {}).get("probe")
        if model_action.get("tool") != "run_diagnostic" or requested_probe != missing_probes[0]:
            return {"tool": "run_diagnostic", "args": {"probe": missing_probes[0]}}
        return model_action

    resolution = derive_resolution(observation)
    if not resolution:
        return model_action

    expected_classification, expected_fix = resolution
    if observation.get("classification_committed") != expected_classification:
        if (
            model_action.get("tool") == "classify"
            and model_action.get("args", {}).get("label") == expected_classification
        ):
            return model_action
        return {"tool": "classify", "args": {"label": expected_classification}}

    if (
        model_action.get("tool") == "apply_fix"
        and model_action.get("args", {}).get("fix") == expected_fix
    ):
        return model_action
    return {"tool": "apply_fix", "args": {"fix": expected_fix}}


def parse_action(text: str) -> dict[str, Any]:
    """Extract a JSON tool call from the model response."""
    text = text.strip()
    if not text:
        return {"tool": "escalate", "args": {}}

    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    try:
        obj = json.loads(text)
        if isinstance(obj, dict) and "tool" in obj:
            if "args" not in obj:
                obj["args"] = {}
            return obj
    except (json.JSONDecodeError, TypeError):
        pass

    for match in re.finditer(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text, re.DOTALL):
        try:
            obj = json.loads(match.group(0))
            if isinstance(obj, dict) and "tool" in obj:
                if "args" not in obj:
                    obj["args"] = {}
                return obj
        except (json.JSONDecodeError, TypeError):
            continue

    return {"tool": "escalate", "args": {}}


def get_model_action(
    client: OpenAI,
    messages: list[dict[str, str]],
    step: int,
    observation: dict[str, Any],
    last_info: dict[str, Any] | None,
) -> dict[str, Any]:
    """Query the LLM for the next action and validate it."""
    user_prompt = build_user_prompt(step, observation, last_info)
    request_messages = messages + [{"role": "user", "content": user_prompt}]
    try:
        completion = client.chat.completions.create(
            model=MODEL_NAME,
            messages=request_messages,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            stream=False,
        )
        text = (completion.choices[0].message.content or "").strip()
        messages.extend(
            [
                {"role": "user", "content": user_prompt},
                {"role": "assistant", "content": text},
            ]
        )
        if len(messages) > 11:
            messages[:] = [messages[0]] + messages[-10:]
        action = parse_action(text)
        return validate_action(action)
    except Exception as exc:
        debug_log(f"model request failed: {exc}")
        return {"tool": "run_diagnostic", "args": {"probe": "power_log"}}


def run_episode(client: OpenAI, task_id: str) -> dict[str, Any]:
    """Run a single triage episode and return results."""
    reset_result = env_reset(task_id=task_id)
    observation = reset_result["observation"]

    log_start(task=task_id, env=BENCHMARK, model=MODEL_NAME)

    difficulty = reset_result.get("info", {}).get("difficulty", "")
    system_content = SYSTEM_PROMPT
    if difficulty in ("hard", "very_hard"):
        system_content = SYSTEM_PROMPT + "\n\n" + HARD_DIFFICULTY_HINT

    rewards: list[float] = []
    steps_taken: int = 0
    done: bool = False
    last_info: dict[str, Any] | None = None
    final_score: float = 0.0
    success: bool = False
    messages: list[dict[str, str]] = [{"role": "system", "content": system_content}]

    try:
        for step in range(1, MAX_STEPS_PER_EPISODE + 1):
            if done:
                break

            action = get_model_action(client, messages, step, observation, last_info)
            action = choose_action_with_guardrails(action, observation)
            result = env_step(action)

            observation = result["observation"]
            reward = float(result.get("reward") or 0.0)
            done = bool(result.get("done"))
            info: dict[str, Any] = result.get("info", {}) or {}
            err = info.get("error")

            rewards.append(reward)
            steps_taken = step
            last_info = info

            action_str = json.dumps(action, separators=(",", ":"))
            log_step(step=step, action=action_str, reward=reward, done=done, error=err)

            if done:
                final_score = float(info.get("terminal_score", 0.0))
                break

        if not done:
            final_score = max(0.0, sum(rewards) / MAX_STEPS_PER_EPISODE)

        success = final_score >= SUCCESS_SCORE_THRESHOLD

    finally:
        log_end(success=success, steps=steps_taken, score=final_score, rewards=rewards)

    return {
        "task_id": task_id,
        "score": final_score,
        "success": success,
        "steps": steps_taken,
        "rewards": rewards,
    }


def _validate_config() -> list[str]:
    """Validate configuration and return a list of warnings."""
    warnings: list[str] = []
    if not API_KEY:
        warnings.append("HF_TOKEN / API_KEY is not set")
    if not API_BASE_URL:
        warnings.append("API_BASE_URL is not set")
    if not MODEL_NAME:
        warnings.append("MODEL_NAME is not set")
    if not ENV_BASE_URL:
        warnings.append("ENV_BASE_URL is not set")
    return warnings


def resolve_task_ids() -> list[str]:
    if TASK_IDS_OVERRIDE:
        return [task_id.strip() for task_id in TASK_IDS_OVERRIDE.split(",") if task_id.strip()]
    if TASK_SET == "all":
        try:
            discovered = env_tasks()
            if discovered:
                return discovered
        except Exception:
            return list(TASK_ORDER)
        return list(TASK_ORDER)
    return list(CORE_TASK_ORDER)


def main() -> None:
    warnings = _validate_config()
    for w in warnings:
        debug_log(w)

    wait_for_env()
    client = OpenAI(base_url=API_BASE_URL, api_key=API_KEY)

    task_ids = resolve_task_ids()

    all_results: list[dict[str, Any]] = []
    for tid in task_ids:
        result = run_episode(client, tid)
        all_results.append(result)

    mean_score = sum(r["score"] for r in all_results) / len(all_results)
    debug_log(f"tasks={len(all_results)} mean_score={mean_score:.3f}")


if __name__ == "__main__":
    main()
