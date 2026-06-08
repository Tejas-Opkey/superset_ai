# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.
"""Flask blueprint exposing a tiny AI assistant HTTP API.

Provides a synchronous Flask-friendly wrapper around the async
`agents.Runner.run(...)` call. If the optional `agents` package is not
installed, the agent module will provide a safe stub that does not
perform external actions.
"""
from __future__ import annotations

import asyncio
from typing import Any, TypedDict

from flask import Blueprint, current_app, jsonify, request

from superset.ai_assistant.agent import get_agent
from superset.ai_assistant import settings

bp = Blueprint("ai_assistant", __name__, url_prefix="/ai-assistant")


class _HistoryMessage(TypedDict):
    role: str
    content: str


def _build_prompt_from_history(
    prompt: str,
    messages: list[_HistoryMessage] | None,
    max_messages: int = 20,
) -> str:
    """Build a single string prompt including prior chat messages.

    The OpenAI Agents SDK `Runner.run` in this integration is invoked with a
    plain string input. To preserve context, we serialize the last N messages
    into a compact transcript.
    """
    if not messages:
        return prompt

    clipped = messages[-max_messages:]
    lines: list[str] = []
    for msg in clipped:
        role = (msg.get("role") or "").strip().lower()
        content = (msg.get("content") or "").strip()
        if not content:
            continue
        if role not in {"user", "assistant"}:
            role = "user"
        lines.append(f"{role}: {content}")

    # Always end with the new user prompt.
    lines.append(f"user: {prompt}")
    return "\n".join(lines)


async def _run_with_agents_sdk(message: str) -> str:
    """Run a single chat turn using the optional OpenAI Agents SDK.

    The Agents SDK MCP SSE client requires an explicit connection lifecycle.
    We use the async context manager to ensure `connect()` is called before
    any MCP tool discovery/calls occur.
    """

    # These imports are optional. If missing, callers should fall back.
    from agents import Agent, Runner  # type: ignore
    from agents.mcp import MCPServerSse  # type: ignore

    async with MCPServerSse(
        params={"url": settings.MCP_URL},
        client_session_timeout_seconds=settings.MCP_CLIENT_SESSION_TIMEOUT_SECONDS,
    ) as mcp_server:
        agent = Agent(
            name=settings.MODEL_NAME or "BIStudio Assistant",
            model=settings.MODEL_NAME,
            instructions=settings.CHAT_SYSTEM_PROMPT,
            mcp_servers=[mcp_server],
        )
        # Allow more steps for workflows that involve multiple MCP calls.
        result = await Runner.run(agent, message, max_turns=settings.MAX_TURNS)
        return getattr(result, "final_output", str(result))


async def _chat_async(message: str, timeout: int | None = 30) -> str:
    """Internal async handler that runs the agent and returns text output.

    Uses `agents.Runner` if available; callers should wrap this in
    `asyncio.run()` for synchronous contexts.
    """
    # Prefer the optional Agents SDK when installed.
    # If it's not installed, fall back to the stub agent's `.run()`.
    try:
        coro = _run_with_agents_sdk(message)
    except ImportError:
        agent = get_agent()
        coro = agent.run(message)

    if timeout:
        result = await asyncio.wait_for(coro, timeout)
    else:
        result = await coro

    # `_run_with_agents_sdk` returns a string.
    # The stub agent returns a string.
    return str(result)


def chat_sync(message: str, timeout: int | None = 30) -> str:
    """Synchronous wrapper for `_chat_async` for Flask endpoints.

    Uses `asyncio.run()` so it is safe to call from a standard WSGI
    Flask app. In async server contexts (ASGI), consider calling
    `_chat_async` directly.
    """
    return asyncio.run(_chat_async(message, timeout=timeout))


@bp.route("/health", methods=["GET"])  # simple health check
def health():
    return jsonify(
        {
            "status": "ok",
            "service": "ai_assistant",
            "mcp_url": settings.MCP_URL,
            "max_turns": settings.MAX_TURNS,
        }
    )


@bp.route("/query", methods=["POST"])  # basic query endpoint
def query():
    payload = request.get_json(silent=True) or {}
    prompt = payload.get("prompt") or payload.get("query")
    if not prompt:
        return jsonify({"error": "missing 'prompt' in request body"}), 400

    # Optional client-side history (last N messages). Keep this bounded to
    # reduce token cost and prevent unbounded payload growth.
    raw_messages = payload.get("messages")
    messages: list[_HistoryMessage] | None = None
    if isinstance(raw_messages, list):
        messages = [m for m in raw_messages if isinstance(m, dict)]

    # Resolve timeout from payload or app config.
    # This endpoint may involve multiple network roundtrips:
    # Superset -> LLM API and Superset -> MCP (SSE) -> tools.
    # A 30s timeout can be too aggressive for "list datasets"/"generate dashboard".
    default_timeout = int(current_app.config.get("AI_ASSISTANT_TIMEOUT", 120))
    timeout = payload.get("timeout", default_timeout)

    # Build a contextual prompt that includes recent messages.
    context_prompt = _build_prompt_from_history(str(prompt), messages)

    try:
        result_text = chat_sync(context_prompt, timeout=timeout)
        return jsonify({"result": result_text})
    except asyncio.TimeoutError:
        current_app.logger.exception("ai_assistant: agent timed out")
        return jsonify({"error": "agent timeout"}), 504
    except Exception as exc:  # pragma: no cover - runtime dependent
        current_app.logger.exception("ai_assistant: query handler failed")
        return jsonify({"error": str(exc)}), 500
