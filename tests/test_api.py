"""Validator-facing API contract tests without spinning up a live server."""

from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException

from server.main import health, mcp_endpoint, metadata, reset, schema
from server.models import ResetRequest


class DummyRequest:
    def __init__(self, payload: object) -> None:
        self._payload = payload

    async def json(self) -> object:
        return self._payload


def test_health_returns_healthy() -> None:
    assert health()["status"] == "healthy"


def test_metadata_endpoint() -> None:
    body = metadata().model_dump()
    assert body["name"] == "ar-triage-env"
    assert isinstance(body["description"], str)


def test_schema_endpoint() -> None:
    body = schema().model_dump()
    assert isinstance(body["action"], dict)
    assert isinstance(body["observation"], dict)
    assert isinstance(body["state"], dict)


def test_reset_unknown_task_raises_http_400() -> None:
    with pytest.raises(HTTPException) as exc_info:
        reset(ResetRequest(task_id="missing_task"))
    assert exc_info.value.status_code == 400


def test_mcp_endpoint_returns_jsonrpc_payload() -> None:
    body = asyncio.run(mcp_endpoint(DummyRequest({}))).model_dump()
    assert body["jsonrpc"] == "2.0"
    assert body["error"]["code"] == -32601


def test_mcp_tools_list() -> None:
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    body = asyncio.run(mcp_endpoint(DummyRequest(payload))).model_dump()
    tool_names = {tool["name"] for tool in body["result"]["tools"]}
    assert {"reset", "state", "run_diagnostic", "classify", "apply_fix"} <= tool_names
