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

"""Tests for MCP server EventStore creation."""

from unittest.mock import MagicMock, patch


def test_create_event_store_returns_none_when_no_redis_url():
    """EventStore returns None when no Redis URL configured (single-pod mode)."""
    config = {"CACHE_REDIS_URL": None}

    from superset.mcp_service.server import create_event_store

    result = create_event_store(config)

    assert result is None


def test_create_event_store_returns_none_when_empty_config():
    """EventStore returns None when config has no CACHE_REDIS_URL."""
    config = {}

    from superset.mcp_service.server import create_event_store

    result = create_event_store(config)

    assert result is None


def test_create_event_store_creates_event_store_with_redis():
    """EventStore is created with Redis backend when URL is configured."""
    config = {
        "CACHE_REDIS_URL": "redis://localhost:6379/0",
        "event_store_max_events": 50,
        "event_store_ttl": 1800,
    }

    mock_redis_store = MagicMock()
    mock_event_store = MagicMock()

    with patch(
        "superset.mcp_service.server._create_redis_store",
        return_value=mock_redis_store,
    ) as mock_create_store:
        with patch(
            "fastmcp.server.event_store.EventStore",
            return_value=mock_event_store,
        ) as mock_event_store_class:
            from superset.mcp_service.server import create_event_store

            result = create_event_store(config)

            # Verify EventStore was created
            assert result is mock_event_store
            # Verify _create_redis_store was called with prefix wrapper
            mock_create_store.assert_called_once_with(
                config, prefix="mcp_events_", wrap=True
            )
            # Verify EventStore was initialized with correct params
            mock_event_store_class.assert_called_once_with(
                storage=mock_redis_store,
                max_events_per_stream=50,
                ttl=1800,
            )


def test_create_event_store_uses_default_config_values():
    """EventStore uses default values when not specified in config."""
    config = {
        "CACHE_REDIS_URL": "redis://localhost:6379/0",
    }

    mock_redis_store = MagicMock()
    mock_event_store = MagicMock()

    with patch(
        "superset.mcp_service.server._create_redis_store",
        return_value=mock_redis_store,
    ):
        with patch(
            "fastmcp.server.event_store.EventStore",
            return_value=mock_event_store,
        ) as mock_event_store_class:
            from superset.mcp_service.server import create_event_store

            result = create_event_store(config)

            assert result is mock_event_store
            # Verify defaults are used
            mock_event_store_class.assert_called_once_with(
                storage=mock_redis_store,
                max_events_per_stream=100,  # default
                ttl=3600,  # default
            )


def test_suppress_third_party_warnings():
    """Third-party deprecation warnings filters are installed."""
    import re
    import warnings

    from superset.mcp_service.server import _suppress_third_party_warnings

    _suppress_third_party_warnings()

    # Verify marshmallow DeprecationWarning filter is installed
    marshmallow_filters = [
        f
        for f in warnings.filters
        if f[0] == "ignore"
        and f[2] is DeprecationWarning
        and isinstance(f[3], re.Pattern)
        and f[3].pattern == r"marshmallow\..*"
    ]
    assert len(marshmallow_filters) >= 1, (
        "Expected marshmallow DeprecationWarning filter"
    )

    # Verify google FutureWarning filter is installed
    google_filters = [
        f
        for f in warnings.filters
        if f[0] == "ignore"
        and f[2] is FutureWarning
        and isinstance(f[3], re.Pattern)
        and f[3].pattern == r"google\..*"
    ]
    assert len(google_filters) >= 1, "Expected google FutureWarning filter"


def test_create_event_store_returns_none_when_redis_store_fails():
    """EventStore returns None when Redis store creation fails."""
    config = {
        "CACHE_REDIS_URL": "redis://localhost:6379/0",
    }

    with patch(
        "superset.mcp_service.server._create_redis_store",
        return_value=None,  # Simulates Redis store creation failure
    ):
        from superset.mcp_service.server import create_event_store

        result = create_event_store(config)

        assert result is None


def test_run_server_uses_transport_from_env_in_single_pod_mode():
    """run_server should honor FASTMCP_TRANSPORT in single-pod mode."""
    mock_mcp_instance = MagicMock()

    with patch("superset.mcp_service.server.configure_logging"), patch(
        "superset.mcp_service.server._suppress_third_party_warnings"
    ), patch("superset.mcp_service.server.create_mcp_app", return_value=mock_mcp_instance), patch(
        "superset.mcp_service.server.create_event_store", return_value=None
    ), patch.dict(
        "superset.mcp_service.server.os.environ",
        {"FASTMCP_TRANSPORT": "sse", "FASTMCP_RUNNING_5008": ""},
        clear=False,
    ):
        from superset.mcp_service.server import run_server

        run_server(host="127.0.0.1", port=5008, debug=False, use_factory_config=True)

        mock_mcp_instance.run.assert_called_once_with(
            transport="sse",
            host="127.0.0.1",
            port=5008,
            stateless_http=True,
        )


def test_run_server_uses_transport_from_arg_in_multi_pod_mode():
    """run_server should pass transport arg through in multi-pod mode."""
    mock_mcp_instance = MagicMock()
    mock_app = MagicMock()
    mock_mcp_instance.http_app.return_value = mock_app
    mock_event_store = MagicMock()

    with patch("superset.mcp_service.server.configure_logging"), patch(
        "superset.mcp_service.server._suppress_third_party_warnings"
    ), patch("superset.mcp_service.server.create_mcp_app", return_value=mock_mcp_instance), patch(
        "superset.mcp_service.server.create_event_store", return_value=mock_event_store
    ), patch("superset.mcp_service.server.uvicorn.run"):
        from superset.mcp_service.server import run_server

        run_server(
            host="127.0.0.1",
            port=5008,
            debug=False,
            transport="sse",
            use_factory_config=True,
        )

        mock_mcp_instance.http_app.assert_called_once_with(
            transport="sse",
            event_store=mock_event_store,
            stateless_http=True,
        )
