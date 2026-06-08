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
"""Agent helper for the Superset AI assistant.

This module lazy-initializes a real `Agent` from the optional `agents`
package. If the `agents` package is not available, a safe stub agent is
provided so importing this module does not break the Superset web app.

Use `get_agent()` to retrieve the active agent instance. Call
`set_agent()` to register a custom agent (for testing or runtime
injection).
"""
from __future__ import annotations

from typing import Any, Optional
import logging

from superset.ai_assistant import settings

logger = logging.getLogger(__name__)

# Module-level cached agent instance
_AGENT: Optional[Any] = None


class _StubAgent:
    """A safe, local fallback agent used when the `agents` package is
    unavailable. It provides the same `run`/`run_sync` interface used by
    the example code, but performs no external network calls.
    """

    def __init__(self, name: str = "BIStudio Assistant", model: str = "gpt-5") -> None:
        self.name = name
        self.model = model

    async def run(self, prompt: str, **kwargs: Any) -> str:
        # Minimal async stub — short sleep omitted to keep fast
        return f"[stub:{self.model}] received: {prompt}"

    def run_sync(self, prompt: str, **kwargs: Any) -> str:
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self.run(prompt, **kwargs))


def create_real_agent() -> Any:
    """Attempt to construct a real Agent using the optional `agents`
    package. Raises ImportError if the dependency is not installed.
    """
    # Import inside function to avoid import-time errors when package missing
    from agents import Agent
    from agents.mcp import MCPServerSse

    mcp_server = MCPServerSse(params={"url": settings.MCP_URL})

    return Agent(
        name=settings.MODEL_NAME or "BIStudio Assistant",
        model=settings.MODEL_NAME,
        instructions=settings.CHAT_SYSTEM_PROMPT,
        mcp_servers=[mcp_server],
    )


def get_agent() -> Any:
    """Return a cached agent instance, creating it lazily.

    If the `agents` package is not available, returns a `_StubAgent`.
    """
    global _AGENT
    if _AGENT is not None:
        return _AGENT

    try:
        _AGENT = create_real_agent()
        logger.info("ai_assistant: created real Agent instance")
    except Exception as exc:  # pragma: no cover - environment dependent
        logger.warning("ai_assistant: failed to create real Agent, using stub: %s", exc)
        _AGENT = _StubAgent()

    return _AGENT


def set_agent(agent: Any) -> None:
    """Register a custom agent instance (useful for tests or runtime
    injection).
    """
    global _AGENT
    _AGENT = agent


__all__ = ["get_agent", "set_agent"]