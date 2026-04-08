"""HTTP API for the AR glasses support triage environment."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request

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
