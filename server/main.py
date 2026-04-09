"""HTTP API for the AR glasses support triage environment."""

from __future__ import annotations

import copy
import json
import textwrap
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .env import ARTriageEnv
from .models import (
    EnvironmentMetadata,
    EnvState,
    JsonRpcError,
    JsonRpcResponse,
    ResetRequest,
    ResetResult,
    SchemaResponse,
    StepResult,
    TriageAction,
    TriageObservation,
)
from .tasks import TASK_ORDER, TASKS

_STATIC_DIR = Path(__file__).parent / "static"

ENV_NAME = "ar-triage-env"
ENV_VERSION = "1.0.0"
ENV_DESCRIPTION = (
    "Environment where an agent triages AR glasses support "
    "tickets using diagnostic tools, structured classifications, and fixes."
)
MCP_ACTION_TOOLS = {
    "ask_user",
    "run_diagnostic",
    "classify",
    "apply_fix",
    "escalate",
}

app = FastAPI(
    title="AR Glasses Support Triage",
    description=ENV_DESCRIPTION,
    version=ENV_VERSION,
)

if _STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")

_env = ARTriageEnv()


@app.get("/")
def root() -> dict:
    return {
        "name": ENV_NAME,
        "version": ENV_VERSION,
        "tasks": TASK_ORDER,
        "endpoints": [
            "/reset",
            "/step",
            "/state",
            "/metadata",
            "/schema",
            "/mcp",
            "/health",
            "/tasks",
        ],
    }


@app.get("/health")
def health() -> dict:
    return {"status": "healthy"}


@app.get("/metadata", response_model=EnvironmentMetadata)
def metadata() -> EnvironmentMetadata:
    return EnvironmentMetadata(
        name=ENV_NAME,
        description=ENV_DESCRIPTION,
        version=ENV_VERSION,
        author="AR Glasses Support Triage Team",
        tags=["openenv", "llm-agents", "support-triage", "tool-use"],
        tasks=TASK_ORDER,
    )


@app.get("/schema", response_model=SchemaResponse)
def schema() -> SchemaResponse:
    return SchemaResponse(
        action=TriageAction.model_json_schema(),
        observation=TriageObservation.model_json_schema(),
        state=EnvState.model_json_schema(),
    )


@app.post("/reset", response_model=ResetResult)
def reset(req: ResetRequest | None = None) -> ResetResult:
    task_id = req.task_id if req and req.task_id else None
    if task_id and task_id not in TASKS:
        raise HTTPException(status_code=400, detail=f"unknown task_id: {task_id}")
    return _env.reset_episode(task_id=task_id)


@app.post("/step", response_model=StepResult)
def step(action: TriageAction) -> StepResult:
    return _env.step(action)


@app.get("/state", response_model=EnvState)
def state() -> EnvState:
    return _env.state()


@app.get("/tasks")
def tasks() -> dict:
    """Return the registered task list."""
    return {
        "tasks": [
            {
                "task_id": tid,
                "difficulty": TASKS[tid]["difficulty"],
                "ticket_id": TASKS[tid]["ticket"]["ticket_id"],
            }
            for tid in TASK_ORDER
        ]
    }


@app.get("/ui", response_class=HTMLResponse)
def ui_dashboard() -> HTMLResponse:
    html_path = _STATIC_DIR / "index.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="Dashboard not found")
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.post("/ui/run")
async def ui_run(request: Request) -> StreamingResponse:
    """Run a full agent episode and stream step events as SSE."""
    body = await request.json()
    task_id = body.get("task_id")
    model = body.get("model", "qwen2.5:7b")

    if not task_id or task_id not in TASKS:
        raise HTTPException(status_code=400, detail=f"unknown task_id: {task_id}")

    async def event_stream():
        import asyncio
        from concurrent.futures import ThreadPoolExecutor

        loop = asyncio.get_event_loop()
        executor = ThreadPoolExecutor(max_workers=1)

        def run_episode():
            import copy
            import requests as _req
            from openai import OpenAI

            OLLAMA_URL = "http://localhost:11434/v1"
            MAX_STEPS = 12
            TEMPERATURE = 0.0
            MAX_TOKENS = 400
            HARD_HINT = (
                "This is a challenging case. The user's self-diagnosis is likely incorrect. "
                "Check process_log and session_log early before accepting any hardware fault claim."
            )
            SYSTEM_PROMPT = textwrap.dedent("""\
                You are a support engineer for Meta Ray-Ban Smart Glasses.
                Your goal is the correct diagnosis with as few tool calls as possible.
                Respond with exactly one JSON tool call on one line.
                Do not write markdown or extra prose.

                Tools:
                  {"tool": "run_diagnostic", "args": {"probe": "<probe_name>"}}
                    probes: power_log, thermal_log, display_log, process_log,
                            bluetooth_log, session_log, privacy_log
                  {"tool": "ask_user", "args": {"question": "<text>"}}
                  {"tool": "classify", "args": {"label": "<classification>"}}
                    Must be one of: charging_hardware_fault, thermal_throttling,
                    display_panel_degradation, firmware_bug, rogue_background_process,
                    bluetooth_pairing_failure, user_software_issue, capture_led_fault, unknown
                  {"tool": "apply_fix", "args": {"fix": "<fix_name>"}}
                    Must be one of: rma_charging_module, rma_display_panel, rma_capture_led_assembly,
                    firmware_rollback, firmware_update, kill_rogue_process,
                    reset_bluetooth_stack, user_education_uninstall_app,
                    escalate_to_hardware_team, no_action_needed
                  {"tool": "escalate", "args": {}}

                Rules: Classify before applying a fix. Never request hardware replacement without telemetry evidence.
                Output format: {"tool":"run_diagnostic","args":{"probe":"power_log"}}""")

            VALID_TOOLS = {"run_diagnostic", "ask_user", "classify", "apply_fix", "escalate"}
            VALID_PROBES = {"power_log","thermal_log","display_log","process_log","bluetooth_log","session_log","privacy_log"}
            VALID_CLS = {"charging_hardware_fault","thermal_throttling","display_panel_degradation","firmware_bug","rogue_background_process","bluetooth_pairing_failure","user_software_issue","capture_led_fault","unknown"}
            VALID_FIXES = {"rma_charging_module","rma_display_panel","rma_capture_led_assembly","firmware_rollback","firmware_update","kill_rogue_process","reset_bluetooth_stack","user_education_uninstall_app","escalate_to_hardware_team","no_action_needed"}

            def _validate(action):
                import re
                tool = action.get("tool")
                args = action.get("args", {})
                if tool not in VALID_TOOLS:
                    return {"tool": "escalate", "args": {}}
                if tool == "run_diagnostic" and args.get("probe") not in VALID_PROBES:
                    return {"tool": "run_diagnostic", "args": {"probe": "power_log"}}
                if tool == "classify" and args.get("label") not in VALID_CLS:
                    return {"tool": "escalate", "args": {}}
                if tool == "apply_fix" and args.get("fix") not in VALID_FIXES:
                    return {"tool": "escalate", "args": {}}
                return {"tool": tool, "args": args}

            def _parse(text):
                import re
                text = text.strip()
                text = re.sub(r"^```(?:json)?\s*", "", text)
                text = re.sub(r"\s*```$", "", text)
                try:
                    obj = json.loads(text)
                    if isinstance(obj, dict) and "tool" in obj:
                        return obj
                except Exception:
                    pass
                for m in re.finditer(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text, re.DOTALL):
                    try:
                        obj = json.loads(m.group(0))
                        if isinstance(obj, dict) and "tool" in obj:
                            return obj
                    except Exception:
                        continue
                return {"tool": "escalate", "args": {}}

            events = []
            env = ARTriageEnv()
            reset_result = env.reset_episode(task_id)
            obs = reset_result.observation
            info_init = reset_result.info

            difficulty = info_init.get("difficulty", "")
            sys_content = SYSTEM_PROMPT
            if difficulty in ("hard", "very_hard"):
                sys_content = SYSTEM_PROMPT + "\n\n" + HARD_HINT

            try:
                client = OpenAI(base_url=OLLAMA_URL, api_key="ollama")
            except Exception as e:
                events.append({"type": "error", "message": f"Cannot connect to Ollama: {e}"})
                return events

            messages = [{"role": "system", "content": sys_content}]
            done = False
            last_info = None

            for step in range(1, MAX_STEPS + 1):
                if done:
                    break

                obs_dict = obs.model_dump()
                steps_rem = obs_dict.get("steps_remaining", 0)
                urgency = ""
                if steps_rem <= 4:
                    urgency = "\nYou must classify and apply a fix now. Do not run more diagnostics."
                elif steps_rem <= 8:
                    urgency = "\nStart converging. Run at most one more diagnostic if genuinely needed."

                ticket = obs_dict["ticket"]
                tool_log = obs_dict.get("tool_log", [])
                log_block = "\n".join(
                    f"  step {e['step']}: {e['tool']}({json.dumps(e['args'])}) -> {json.dumps(e.get('result', {}))[:200]}"
                    for e in tool_log[-6:]
                ) or "  (none yet)"

                user_prompt = textwrap.dedent(f"""\
                    Step: {step}
                    Steps remaining: {steps_rem}{urgency}

                    TICKET {ticket['ticket_id']} ({ticket['device_model']}, fw {ticket['firmware_version']}):
                    {ticket['user_report']}

                    Classification committed: {obs_dict.get('classification_committed')}
                    Fix committed: {obs_dict.get('fix_committed')}

                    Recent tool calls:
                    {log_block}

                    Respond with exactly one JSON tool call.""").strip()

                req_msgs = messages + [{"role": "user", "content": user_prompt}]
                try:
                    completion = client.chat.completions.create(
                        model=model,
                        messages=req_msgs,
                        temperature=TEMPERATURE,
                        max_tokens=MAX_TOKENS,
                        stream=False,
                    )
                    text = (completion.choices[0].message.content or "").strip()
                    messages.extend([
                        {"role": "user", "content": user_prompt},
                        {"role": "assistant", "content": text},
                    ])
                    if len(messages) > 11:
                        messages[:] = [messages[0]] + messages[-10:]
                    action = _validate(_parse(text))
                except Exception as exc:
                    action = {"tool": "run_diagnostic", "args": {"probe": "power_log"}}

                result = env.step(TriageAction(tool=action["tool"], args=action.get("args", {})))
                obs = result.observation
                reward = result.reward
                done = result.done
                step_info = result.info

                events.append({
                    "type": "step",
                    "step": step,
                    "tool": action["tool"],
                    "args": action.get("args", {}),
                    "result": step_info.get("tool_result"),
                    "reward": reward,
                    "info": step_info,
                    "observation": obs.model_dump(),
                })

                last_info = step_info

                if done:
                    events.append({
                        "type": "done",
                        "terminal_score": step_info.get("terminal_score", 0.0),
                        "rubric": step_info.get("rubric", {}),
                    })
                    break

            if not done:
                events.append({"type": "done", "terminal_score": 0.0, "rubric": {}})

            return events

        events = await loop.run_in_executor(executor, run_episode)
        for ev in events:
            yield f"data: {json.dumps(ev)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


def _rpc_error(code: int, message: str, request_id: str | int | None = None) -> JsonRpcResponse:
    return JsonRpcResponse(id=request_id, error=JsonRpcError(code=code, message=message))


def _rpc_success(result: Any, request_id: str | int | None = None) -> JsonRpcResponse:
    return JsonRpcResponse(id=request_id, result=result)


def _mcp_tools() -> list[dict[str, Any]]:
    return [
        {
            "name": "reset",
            "description": "Reset the environment. Optional arguments: task_id.",
            "inputSchema": {
                "type": "object",
                "properties": {"task_id": {"type": "string"}},
            },
        },
        {
            "name": "state",
            "description": "Return the current environment state.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "run_diagnostic",
            "description": "Run a diagnostic probe against simulated telemetry.",
            "inputSchema": {
                "type": "object",
                "properties": {"probe": {"type": "string"}},
                "required": ["probe"],
            },
        },
        {
            "name": "ask_user",
            "description": "Ask the simulated user a clarifying question.",
            "inputSchema": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
            },
        },
        {
            "name": "classify",
            "description": "Commit to an issue classification.",
            "inputSchema": {
                "type": "object",
                "properties": {"label": {"type": "string"}},
                "required": ["label"],
            },
        },
        {
            "name": "apply_fix",
            "description": "Commit to a fix and terminate the episode.",
            "inputSchema": {
                "type": "object",
                "properties": {"fix": {"type": "string"}},
                "required": ["fix"],
            },
        },
        {
            "name": "escalate",
            "description": "Escalate the ticket to a human engineer.",
            "inputSchema": {"type": "object", "properties": {}},
        },
    ]


@app.post("/mcp", response_model=JsonRpcResponse)
async def mcp_endpoint(request_raw: Request) -> JsonRpcResponse:
    try:
        payload = await request_raw.json()
    except Exception:
        return _rpc_error(code=-32700, message="Parse error")

    if not isinstance(payload, dict):
        return _rpc_error(code=-32600, message="Invalid Request")

    request_id = payload.get("id")
    method = payload.get("method")
    params = payload.get("params") or {}

    if method == "initialize":
        return _rpc_success(
            {
                "serverInfo": {"name": ENV_NAME, "version": ENV_VERSION},
                "capabilities": {"tools": True},
            },
            request_id=request_id,
        )

    if method == "tools/list":
        return _rpc_success({"tools": _mcp_tools()}, request_id=request_id)

    if method != "tools/call":
        return _rpc_error(code=-32601, message="Method not found", request_id=request_id)

    if not isinstance(params, dict):
        return _rpc_error(code=-32602, message="Invalid params", request_id=request_id)

    tool_name = params.get("name")
    arguments = params.get("arguments") or {}
    if not isinstance(arguments, dict):
        return _rpc_error(code=-32602, message="Invalid params", request_id=request_id)

    if tool_name == "reset":
        task_id = arguments.get("task_id")
        if task_id is not None and task_id not in TASKS:
            return _rpc_error(code=-32602, message=f"unknown task_id: {task_id}", request_id=request_id)
        return _rpc_success(_env.reset_episode(task_id=task_id).model_dump(), request_id=request_id)

    if tool_name == "state":
        return _rpc_success(_env.state().model_dump(), request_id=request_id)

    if tool_name not in MCP_ACTION_TOOLS:
        return _rpc_error(code=-32601, message=f"Unknown tool: {tool_name}", request_id=request_id)

    try:
        action = TriageAction(tool=tool_name, args=arguments)
    except Exception as exc:
        return _rpc_error(code=-32602, message=f"Invalid params: {exc}", request_id=request_id)

    return _rpc_success(_env.step(action).model_dump(), request_id=request_id)
