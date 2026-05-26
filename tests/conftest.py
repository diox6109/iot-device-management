"""Shared pytest fixtures and configuration for IoT Device Management tests."""

import pytest
from unittest.mock import Mock, MagicMock
import json


@pytest.fixture
def mock_logger():
    """Create a mock logger for testing."""
    logger = Mock()
    logger.log = Mock()
    logger.callback = Mock()
    return logger


@pytest.fixture
def mock_websocket_app():
    """Create a mock WebSocketApp instance."""
    ws_app = MagicMock()
    ws_app.send = Mock()
    ws_app.close = Mock()
    return ws_app


@pytest.fixture
def sample_handshake_payload():
    """Return a valid handshake payload."""
    return {
        "action": "handshake",
        "clientId": "tkinter-client-001",
        "version": "1.0.0",
        "capabilities": ["websocket", "http", "json"],
    }


@pytest.fixture
def sample_handshake_response():
    """Return a valid handshake response from server."""
    return json.dumps({
        "action": "handshake_response",
        "status": "success",
        "serverId": "server-001",
        "capabilities": ["websocket", "http", "json"],
    })


@pytest.fixture
def sample_ping_payload():
    """Return a valid ping payload."""
    return {
        "action": "ping",
        "timestamp": "2026-03-27T12:00:00Z",
    }


@pytest.fixture
def sample_login_payload():
    """Return a valid login payload."""
    return {
        "action": "login",
        "username": "test_user",
        "token": "test-token",
    }
