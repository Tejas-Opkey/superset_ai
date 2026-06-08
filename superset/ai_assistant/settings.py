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
"""Settings for the Superset AI assistant package.

These are safe defaults and can be overridden from the Flask
app config using the `AI_ASSISTANT_*` keys (see `load_app_settings`).
"""
import os

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

MODEL_NAME = os.getenv(
    "CHAT_MODEL",
    "gpt-5",
)

MCP_URL = os.getenv(
    "MCP_URL",
    "http://localhost:5008/sse",
)

# Limits the internal OpenAI Agents SDK loop. Each "turn" may involve one or
# more model calls and MCP tool calls. If the agent cannot converge quickly,
# the SDK raises `MaxTurnsExceeded`.
MAX_TURNS = int(
    os.getenv(
        "AI_ASSISTANT_MAX_TURNS",
        "25",
    )
)

# The Agents SDK SSE MCP client has a default per-tool call timeout of 5s.
# Increase this when MCP tools do multi-step work (SQL queries, chart creation)
# or when running in slower environments.
MCP_CLIENT_SESSION_TIMEOUT_SECONDS = float(
    os.getenv(
        "AI_ASSISTANT_MCP_CLIENT_SESSION_TIMEOUT_SECONDS",
        "25",
    )
)

CHAT_SYSTEM_PROMPT = """
You are a BIStudio AI Assistant.

Rules:
1. Use MCP tools whenever possible.
2. Actually perform actions.
3. Never explain manual UI steps if a tool exists.
4. Execute actions whenever MCP provides a tool.
5. Be concise.
"""


def load_app_settings(app=None):
    """Load settings from a Flask app config under `AI_ASSISTANT_*` keys.

    Returns a dict with the resolved values. If `app` is None, tries to
    use `flask.current_app` when available.
    """
    try:
        from flask import current_app

        cfg = app.config if app is not None else current_app.config
    except Exception:
        cfg = app.config if app is not None else {}

    def _get(key, default):
        return cfg.get(f"AI_ASSISTANT_{key}", default)

    return {
        "OPENAI_API_KEY": _get("OPENAI_API_KEY", OPENAI_API_KEY),
        "MODEL_NAME": _get("MODEL_NAME", MODEL_NAME),
        "MCP_URL": _get("MCP_URL", MCP_URL),
        "MAX_TURNS": _get("MAX_TURNS", MAX_TURNS),
        "MCP_CLIENT_SESSION_TIMEOUT_SECONDS": _get(
            "MCP_CLIENT_SESSION_TIMEOUT_SECONDS",
            MCP_CLIENT_SESSION_TIMEOUT_SECONDS,
        ),
        "CHAT_SYSTEM_PROMPT": _get("CHAT_SYSTEM_PROMPT", CHAT_SYSTEM_PROMPT),
    }