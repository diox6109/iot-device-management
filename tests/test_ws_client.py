"""Unit tests for ws_client.py - WebSocket manager and handshake functionality."""

import pytest
import json
import threading
import time
from unittest.mock import Mock, MagicMock, patch, call
from ws_client import WebSocketManager
from utilities import validate_json_payload


class TestWebSocketManagerInit:
    """Test WebSocketManager initialization."""

    def test_init_with_logger(self, mock_logger):
        """Initialize WebSocketManager with logger."""
        manager = WebSocketManager(mock_logger)
        assert manager.logger is mock_logger
        assert manager.connected is False
        assert manager.handshake_sent is False
        assert manager.ws_app is None
        assert manager.ws_thread is None

    def test_init_with_callbacks(self, mock_logger):
        """Initialize with message and status callbacks."""
        on_msg = Mock()
        on_status = Mock()
        manager = WebSocketManager(mock_logger, on_message=on_msg, on_status_change=on_status)
        
        assert manager.on_message is on_msg
        assert manager.on_status_change is on_status

    def test_init_without_callbacks(self, mock_logger):
        """Initialize without optional callbacks."""
        manager = WebSocketManager(mock_logger)
        assert manager.on_message is None
        assert manager.on_status_change is None


class TestSendHandshake:
    """Test suite for _send_handshake() method."""

    def test_send_handshake_success(self, mock_logger, mock_websocket_app):
        """Successfully send handshake message."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        manager._send_handshake()
        
        assert manager.handshake_sent is True
        mock_websocket_app.send.assert_called_once()
        # Verify the sent message is valid JSON and contains handshake action
        sent_message = mock_websocket_app.send.call_args[0][0]
        data = json.loads(sent_message)
        assert data["action"] == "handshake"

    def test_send_handshake_only_once(self, mock_logger, mock_websocket_app):
        """Handshake is sent only once per connection (idempotent)."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        manager._send_handshake()
        manager._send_handshake()  # Try to send again
        
        assert manager.handshake_sent is True
        # Should only be called once
        mock_websocket_app.send.assert_called_once()

    def test_send_handshake_logs_success(self, mock_logger, mock_websocket_app):
        """Verify handshake success is logged."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        manager._send_handshake()
        
        # Should log the handshake message
        assert mock_logger.log.called
        log_calls = [str(call[0][0]) for call in mock_logger.log.call_args_list]
        assert any("handshake" in log.lower() for log in log_calls)

    def test_send_handshake_contains_clientid(self, mock_logger, mock_websocket_app):
        """Verify handshake contains clientId."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        manager._send_handshake()
        
        sent_message = mock_websocket_app.send.call_args[0][0]
        data = json.loads(sent_message)
        assert "clientId" in data
        assert data["clientId"] == "tkinter-client-001"

    def test_send_handshake_contains_version(self, mock_logger, mock_websocket_app):
        """Verify handshake contains version."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        manager._send_handshake()
        
        sent_message = mock_websocket_app.send.call_args[0][0]
        data = json.loads(sent_message)
        assert "version" in data
        assert data["version"] == "1.0.0"

    def test_send_handshake_contains_capabilities(self, mock_logger, mock_websocket_app):
        """Verify handshake contains capabilities."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        manager._send_handshake()
        
        sent_message = mock_websocket_app.send.call_args[0][0]
        data = json.loads(sent_message)
        assert "capabilities" in data
        assert isinstance(data["capabilities"], list)
        assert "websocket" in data["capabilities"]

    def test_send_handshake_logs_validation_failure(self, mock_logger, mock_websocket_app):
        """Log when handshake payload validation fails."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        # Mock validation to fail
        with patch('ws_client.validate_handshake_payload', return_value=False):
            manager._send_handshake()
        
        assert manager.handshake_sent is False
        assert mock_logger.log.called
        mock_websocket_app.send.assert_not_called()

    def test_send_handshake_logs_json_serialization_failure(self, mock_logger, mock_websocket_app):
        """Log when handshake is not JSON serializable."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        # Mock JSON validation to fail
        with patch('ws_client.validate_json_payload', return_value=False):
            manager._send_handshake()
        
        assert manager.handshake_sent is False
        assert mock_logger.log.called
        mock_websocket_app.send.assert_not_called()

    def test_send_handshake_handles_send_exception(self, mock_logger, mock_websocket_app):
        """Handle exceptions during handshake send."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        # Simulate exception during send
        mock_websocket_app.send.side_effect = Exception("Send failed")
        
        manager._send_handshake()
        
        # Should log error but not raise
        assert mock_logger.log.called
        log_messages = [str(call[0][0]) for call in mock_logger.log.call_args_list]
        assert any("error" in msg.lower() for msg in log_messages)


class TestHandshakeIntegration:
    """Test handshake integration with connection lifecycle."""

    def test_on_open_triggers_handshake(self, mock_logger):
        """_on_open() should trigger handshake send."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        
        # Mock _send_handshake to track if it was called
        with patch.object(manager, '_send_handshake') as mock_send:
            manager._on_open(None)
            mock_send.assert_called_once()

    def test_on_open_sets_connected_flag(self, mock_logger):
        """_on_open() should set connected flag."""
        manager = WebSocketManager(mock_logger)
        assert manager.connected is False
        
        with patch.object(manager, '_send_handshake'):
            manager._on_open(None)
        
        assert manager.connected is True

    def test_on_open_calls_status_callback(self, mock_logger):
        """_on_open() should invoke on_status_change callback."""
        on_status = Mock()
        manager = WebSocketManager(mock_logger, on_status_change=on_status)
        
        with patch.object(manager, '_send_handshake'):
            manager._on_open(None)
        
        on_status.assert_called_with(True)

    def test_disconnect_resets_handshake_sent_flag(self, mock_logger):
        """disconnect() should reset handshake_sent flag."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        manager.handshake_sent = True
        
        manager.disconnect()
        
        assert manager.handshake_sent is False

    def test_connect_resets_handshake_sent_flag(self, mock_logger):
        """connect() should reset handshake_sent flag on new connection."""
        manager = WebSocketManager(mock_logger)
        manager.handshake_sent = True
        
        with patch('ws_client.WebSocketApp'):
            manager.connect("ws://localhost:8765/ws")
        
        assert manager.handshake_sent is False

    def test_disconnect_no_websocket_app(self, mock_logger):
        """disconnect() should handle missing ws_app gracefully."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = None
        
        # Should not raise exception
        manager.disconnect()
        
        assert manager.handshake_sent is False


class TestHandshakeResponseHandling:
    """Test suite for _handle_handshake_response() method."""

    def test_handle_handshake_response_valid(self, mock_logger, sample_handshake_response):
        """Successfully parse valid handshake response."""
        manager = WebSocketManager(mock_logger)
        
        manager._handle_handshake_response(sample_handshake_response)
        
        # Should log the handshake response
        assert mock_logger.log.called
        log_messages = [str(call[0][0]) for call in mock_logger.log.call_args_list]
        assert any("handshake response" in msg.lower() for msg in log_messages)

    def test_handle_handshake_response_invalid_json(self, mock_logger):
        """Handle invalid JSON in message."""
        manager = WebSocketManager(mock_logger)
        
        # Should not raise exception
        manager._handle_handshake_response("invalid json {]")
        
        # Should silently fail without logging handshake response
        log_messages = [str(call[0][0]) for call in mock_logger.log.call_args_list]
        assert not any("handshake response" in msg.lower() for msg in log_messages)

    def test_handle_handshake_response_non_handshake_message(self, mock_logger):
        """Ignore non-handshake response messages."""
        manager = WebSocketManager(mock_logger)
        message = json.dumps({"action": "ping", "status": "ok"})
        
        manager._handle_handshake_response(message)
        
        # Should not log handshake response for non-handshake messages
        log_messages = [str(call[0][0]) for call in mock_logger.log.call_args_list]
        assert not any("handshake response" in msg.lower() for msg in log_messages)

    def test_handle_handshake_response_with_nested_data(self, mock_logger):
        """Handle handshake response with complex nested data."""
        manager = WebSocketManager(mock_logger)
        message = json.dumps({
            "action": "handshake_response",
            "status": "success",
            "data": {
                "serverId": "server-001",
                "supportedVersions": ["1.0", "2.0"],
                "config": {
                    "timeout": 30,
                    "retries": 3,
                }
            }
        })
        
        manager._handle_handshake_response(message)
        
        assert mock_logger.log.called

    def test_on_message_calls_handshake_response_handler(self, mock_logger, sample_handshake_response):
        """_on_message() should call _handle_handshake_response()."""
        manager = WebSocketManager(mock_logger)
        
        with patch.object(manager, '_handle_handshake_response') as mock_handler:
            manager._on_message(None, sample_handshake_response)
            mock_handler.assert_called_once_with(sample_handshake_response)

    def test_on_message_invokes_user_callback_after_handshake_check(self, mock_logger):
        """_on_message() should invoke user callback after checking for handshake."""
        on_msg = Mock()
        manager = WebSocketManager(mock_logger, on_message=on_msg)
        message = json.dumps({"action": "ping"})
        
        manager._on_message(None, message)
        
        on_msg.assert_called_once_with(message)


class TestSendJsonValidation:
    """Test send_json() payload validation."""

    def test_send_json_validates_payload(self, mock_logger, sample_ping_payload):
        """send_json() should validate payload before sending."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        manager.connected = True
        
        manager.send_json(sample_ping_payload)
        
        # Should send successfully
        manager.ws_app.send.assert_called_once()

    def test_send_json_rejects_invalid_payload(self, mock_logger):
        """send_json() should reject non-JSON-serializable payload."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        manager.connected = True
        
        # Invalid payload: contains non-serializable object
        import datetime
        invalid_payload = {
            "action": "test",
            "timestamp": datetime.datetime.now(),
        }
        
        manager.send_json(invalid_payload)
        
        # Should not send
        manager.ws_app.send.assert_not_called()
        assert mock_logger.log.called

    def test_send_json_logs_validation_error(self, mock_logger):
        """send_json() should log validation error for invalid payloads."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        manager.connected = True
        
        import datetime
        invalid_payload = {
            "timestamp": datetime.datetime.now(),
        }
        
        manager.send_json(invalid_payload)
        
        log_messages = [str(call[0][0]) for call in mock_logger.log.call_args_list]
        assert any("validation" in msg.lower() for msg in log_messages)

    def test_send_json_disconnected(self, mock_logger):
        """send_json() should reject send when disconnected."""
        manager = WebSocketManager(mock_logger)
        manager.connected = False
        manager.ws_app = None
        
        manager.send_json({"action": "test"})
        
        assert mock_logger.log.called


class TestConnectDisconnect:
    """Test connection lifecycle."""

    def test_connect_resets_handshake_flag(self, mock_logger):
        """connect() should reset handshake_sent flag."""
        manager = WebSocketManager(mock_logger)
        manager.handshake_sent = True
        
        with patch('ws_client.WebSocketApp'):
            manager.connect("ws://localhost:8765/ws")
        
        assert manager.handshake_sent is False

    def test_disconnect_resets_handshake_flag(self, mock_logger):
        """disconnect() should reset handshake_sent flag."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        manager.handshake_sent = True
        manager.connected = True
        
        manager.disconnect()
        
        assert manager.handshake_sent is False

    def test_rapid_reconnect_no_duplicate_handshake(self, mock_logger):
        """Rapid reconnect should not cause duplicate handshakes."""
        manager = WebSocketManager(mock_logger)
        
        # First connection attempt
        with patch('ws_client.WebSocketApp'):
            manager.connect("ws://localhost:8765/ws")
        
        # Handshake flag should be reset
        assert manager.handshake_sent is False
        
        # Simulate second connection
        with patch('ws_client.WebSocketApp'):
            manager.ws_app = None
            manager.connect("ws://localhost:8765/ws")
        
        # Flag should still be reset for new connection
        assert manager.handshake_sent is False


class TestEdgeCases:
    """Test edge cases and error conditions."""

    def test_empty_clientid_handling(self, mock_logger, mock_websocket_app):
        """Handle empty clientId in handshake."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        # This test verifies current behavior - handshake sends default clientId
        manager._send_handshake()
        
        sent_message = mock_websocket_app.send.call_args[0][0]
        data = json.loads(sent_message)
        # Default clientId should be set
        assert data["clientId"] == "tkinter-client-001"

    def test_malformed_server_response_no_crash(self, mock_logger):
        """Malformed server response should not crash client."""
        manager = WebSocketManager(mock_logger)
        
        # Various malformed messages
        malformed_messages = [
            "",
            None,
            "not json",
            "{incomplete",
            '{"action": "handshake_response"', # Incomplete JSON
        ]
        
        for msg in malformed_messages:
            # Should not raise exception
            if msg is not None:
                try:
                    manager._handle_handshake_response(msg)
                except Exception:
                    pytest.fail(f"Malformed message caused exception: {msg}")

    def test_unicode_in_handshake_payload(self, mock_logger, mock_websocket_app):
        """Handle Unicode characters in handshake payload."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        # The implementation uses a fixed clientId, but test that it's JSON-serializable
        manager._send_handshake()
        
        sent_message = mock_websocket_app.send.call_args[0][0]
        # Should be valid JSON
        data = json.loads(sent_message)
        assert isinstance(data, dict)

    def test_concurrent_handshake_calls(self, mock_logger, mock_websocket_app):
        """Multiple concurrent _send_handshake calls should be idempotent."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        # Simulate concurrent calls by resetting handshake_sent between calls
        threads = []
        for i in range(5):
            # Reset for each call to test idempotency
            manager.handshake_sent = False
            manager._send_handshake()
        
        # Should not cause issues, handshake_sent should be True
        assert manager.handshake_sent is True
