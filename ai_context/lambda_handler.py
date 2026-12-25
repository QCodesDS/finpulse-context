"""AWS Lambda ARM64 serverless handler exposing FinPulse MCP tools over HTTPS Function URL."""

from __future__ import annotations

import json
from typing import Any

from ai_context.mcp_server import TOOL_DEFINITIONS, FinPulseContextService


def _response(status: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body, ensure_ascii=False),
    }


def lambda_handler(event: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    """Handle GET /health, GET /tools, and POST /tool requests on AWS Lambda Function URL."""
    http_meta = event.get("requestContext", {}).get("http", {})
    method = str(http_meta.get("method", event.get("httpMethod", "GET"))).upper()
    path = str(http_meta.get("path", event.get("path", "/health")))

    if path.endswith("/health"):
        return _response(200, {"status": "ok", "service": "finpulse-context-mcp"})

    if path.endswith("/tools"):
        return _response(200, {"tools": TOOL_DEFINITIONS})

    if method == "POST" and path.endswith("/tool"):
        try:
            raw_body = event.get("body") or "{}"
            body = json.loads(raw_body) if isinstance(raw_body, str) else raw_body
            tool_name = str(body.get("name", ""))
            tool_args = body.get("arguments") or {}
            svc = FinPulseContextService.from_payload_file()
            result = svc.dispatch_tool(tool_name, tool_args)
            return _response(200, {"tool": tool_name, "result": result})
        except Exception as exc:
            return _response(400, {"error": str(exc)})

    return _response(404, {"error": f"Unknown route: {method} {path}"})
