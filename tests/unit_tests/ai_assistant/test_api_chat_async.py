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
"""Unit tests for the AI assistant API helpers.

These tests focus on the fallback behavior when the optional `agents`
dependency is not installed.
"""

from __future__ import annotations
from unittest.mock import patch

import pytest


@pytest.mark.asyncio
async def test_chat_async_falls_back_when_agents_missing() -> None:
    """_chat_async should not error when `agents` is not installed.

    It should fall back to calling `agent.run(message)`.
    """

    from superset.ai_assistant import api

    class FakeAgent:
        async def run(self, message: str) -> str:
            return f"fake:{message}"

    real_import = __import__

    def fake_import(name: str, globals=None, locals=None, fromlist=(), level: int = 0):
        if name == "agents":
            raise ImportError("No module named 'agents'")
        return real_import(name, globals, locals, fromlist, level)

    with patch.object(api, "get_agent", return_value=FakeAgent()), patch(
        "builtins.__import__", side_effect=fake_import
    ):
        assert await api._chat_async("hello", timeout=1) == "fake:hello"


def test_settings_max_turns_default_is_int() -> None:
    """MAX_TURNS should parse as an int from env/default."""

    from superset.ai_assistant import settings

    assert isinstance(settings.MAX_TURNS, int)
    assert settings.MAX_TURNS >= 1


def test_build_prompt_from_history_clips_to_last_n_messages() -> None:
    from superset.ai_assistant.api import _build_prompt_from_history

    messages = [
        {"role": "user", "content": f"u{i}"}
        if i % 2 == 0
        else {"role": "assistant", "content": f"a{i}"}
        for i in range(30)
    ]
    prompt = _build_prompt_from_history("final", messages, max_messages=20)
    # Oldest 10 should be clipped
    assert "u0" not in prompt
    assert "a1" not in prompt
    # Recent messages should remain
    assert "u10" in prompt or "a11" in prompt
    assert "user: final" in prompt
