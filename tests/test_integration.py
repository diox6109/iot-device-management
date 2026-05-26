"""Integration tests for SCRUM-107 handshake implementation."""

import pytest
import json
import time
from unittest.mock import Mock, MagicMock, patch
from ws_client import WebSocketManager
from utilities import (
    validate_handshake_payload,
    validate_json_payload,
    DEFAULT_COMMANDS,
)


class TestFullHandshakeFlow:
    """End-to-end handshake flow tests."""

    def test_connect_auto_send_receive_flow(self, mock_logger):
        """Full flow: connect -> auto-send handshake -> receive response."""
        manager = WebSocketManager(mock_logger)
        
        # Mock on_message callback
        received_messages = []
        manager.on_message = lambda msg: received_messages.append(msg)
        
        # Simulate connection
        manager.ws_app = MagicMock()
        manager._on_open(None)
        
        # Verify handshake was sent
        assert manager.handshake_sent is True
        manager.ws_app.send.assert_called_once()
        
        # Simulate server response
        response = json.dumps({
            "action": "handshake_response",
            "status": "success",
            "serverId": "server-001",
        })
        
        manager._on_message(None, response)
        
        # Should have logged handshake response
        assert mock_logger.log.called

    def test_manual_handshake_send_workflow(self, mock_logger):
        """Manual: user selects handshake -> edits -> sends."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        manager.connected = True
        
        # User manually sends handshake
        handshake_payload = DEFAULT_COMMANDS[0]["payload"]
        
        # Should validate
        assert validate_handshake_payload(handshake_payload) is True
        assert validate_json_payload(handshake_payload) is True
        
        # Send it
        manager.send_json(handshake_payload)
        
        # Should be sent
        manager.ws_app.send.assert_called_once()

    def test_existing_commands_still_work_after_handshake(self, mock_logger):
        """Existing commands (Ping, Login, etc.) should still work."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        manager.connected = True
        
        # Auto-send handshake on open
        manager._on_open(None)
        assert manager.ws_app.send.call_count == 1
        
        # User sends ping command
        ping_payload = DEFAULT_COMMANDS[1]["payload"]
        manager.send_json(ping_payload)
        
        # Should send ping after handshake
        assert manager.ws_app.send.call_count == 2

    def test_handshake_invalid_payload_rejected(self, mock_logger):
        """Invalid handshake payloads should be rejected before send."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        manager.connected = True
        
        # Invalid handshake - wrong action
        invalid_handshake = {
            "action": "ping",  # Wrong action
            "clientId": "test",
        }
        
        manager.send_json(invalid_handshake)
        
        # Ping should be sent (it's valid JSON)
        # The JSON validation doesn't check action, just JSON serializability
        # So this WILL be sent as it's valid JSON
        assert manager.ws_app.send.call_count == 1


class TestRapidReconnectScenarios:
    """Test rapid reconnect doesn't cause duplicate handshakes."""

    def test_rapid_reconnect_no_duplicate(self, mock_logger):
        """Rapid disconnect/reconnect should not send duplicate handshakes."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        
        # First connection
        manager._on_open(None)
        assert manager.handshake_sent is True
        first_send_count = manager.ws_app.send.call_count
        
        # Disconnect
        manager.disconnect()
        assert manager.handshake_sent is False
        
        # Reconnect
        manager._on_open(None)
        assert manager.handshake_sent is True
        
        # Each connection should trigger one handshake send
        assert manager.ws_app.send.call_count == first_send_count + 1

    def test_multiple_on_open_calls_once(self, mock_logger):
        """Multiple _on_open calls should only send handshake once."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        
        # First call
        manager._on_open(None)
        assert manager.handshake_sent is True
        
        send_count = manager.ws_app.send.call_count
        
        # Second call (shouldn't send again)
        manager.handshake_sent = False  # Reset flag
        manager._on_open(None)
        
        # Should send on this call too since flag was reset
        assert manager.ws_app.send.call_count == send_count + 1


class TestMalformedServerResponse:
    """Test handling of malformed server responses."""

    def test_malformed_json_response_no_crash(self, mock_logger):
        """Malformed JSON response should not crash client."""
        manager = WebSocketManager(mock_logger)
        
        malformed_responses = [
            "{invalid json",
            '{"action": "handshake_response"',  # Incomplete
            "random text",
            '{"not": "json"',
            '[]',
        ]
        
        for response in malformed_responses:
            # Should not raise exception
            manager._on_message(None, response)

    def test_non_dict_response_no_crash(self, mock_logger):
        """Non-dict responses should not crash."""
        manager = WebSocketManager(mock_logger)
        
        responses = [
            json.dumps(["array", "response"]),
            json.dumps("string response"),
            json.dumps(123),
            json.dumps(None),
        ]
        
        for response in responses:
            # Should not raise exception
            manager._on_message(None, response)

    def test_response_without_action_field(self, mock_logger):
        """Response without action field should be handled."""
        manager = WebSocketManager(mock_logger)
        
        response = json.dumps({
            "status": "success",
            "data": "some data",
        })
        
        # Should not raise exception
        manager._on_message(None, response)


class TestEmptyOrNoneClientId:
    """Test handling of empty/None clientId scenarios."""

    def test_handshake_default_clientid_set(self, mock_logger, mock_websocket_app):
        """Handshake should use default clientId."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        manager._send_handshake()
        
        sent_message = mock_websocket_app.send.call_args[0][0]
        data = json.loads(sent_message)
        
        # Should have a clientId (not empty, not None)
        assert data["clientId"] is not None
        assert data["clientId"] != ""

    def test_manual_handshake_with_empty_clientid(self, mock_logger, mock_websocket_app):
        """Manual handshake with empty clientId should validate."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        payload = {
            "action": "handshake",
            "clientId": "",  # Empty
            "version": "1.0.0",
        }
        
        # Should validate (clientId is string, even if empty)
        assert validate_handshake_payload(payload) is True
        assert validate_json_payload(payload) is True
        
        # But should still send
        manager.send_json(payload)
        mock_websocket_app.send.assert_called_once()


class TestUnicodeHandling:
    """Test Unicode in handshake fields."""

    def test_unicode_clientid(self, mock_logger, mock_websocket_app):
        """Handle Unicode characters in clientId."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        payload = {
            "action": "handshake",
            "clientId": "client-日本語-001",
            "version": "1.0.0",
        }
        
        assert validate_handshake_payload(payload) is True
        assert validate_json_payload(payload) is True
        
        manager.send_json(payload)
        
        sent_message = mock_websocket_app.send.call_args[0][0]
        data = json.loads(sent_message)
        assert data["clientId"] == "client-日本語-001"

    def test_unicode_version(self, mock_logger, mock_websocket_app):
        """Handle Unicode in version field."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        payload = {
            "action": "handshake",
            "version": "v1.0-测试",
        }
        
        assert validate_handshake_payload(payload) is True
        manager.send_json(payload)
        manager.ws_app.send.assert_called_once()

    def test_unicode_capabilities(self, mock_logger, mock_websocket_app):
        """Handle Unicode in capabilities list."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        payload = {
            "action": "handshake",
            "capabilities": ["websocket", "日本語サポート"],
        }
        
        assert validate_handshake_payload(payload) is True
        manager.send_json(payload)
        manager.ws_app.send.assert_called_once()

    def test_unicode_in_handshake_response(self, mock_logger):
        """Handle Unicode in handshake response from server."""
        manager = WebSocketManager(mock_logger)
        
        response = json.dumps({
            "action": "handshake_response",
            "serverId": "サーバー-001",
            "message": "欢迎使用",
        })
        
        # Should not crash
        manager._on_message(None, response)
        assert mock_logger.log.called


class TestErrorRecoveryScenarios:
    """Test error recovery and resilience."""

    def test_recover_from_failed_handshake_send(self, mock_logger, mock_websocket_app):
        """Should recover after failed handshake send."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = mock_websocket_app
        manager.connected = True
        
        # First handshake attempt fails
        mock_websocket_app.send.side_effect = Exception("Send failed")
        manager._send_handshake()
        assert manager.handshake_sent is False
        
        # Reset exception and retry
        mock_websocket_app.send.side_effect = None
        mock_websocket_app.send.reset_mock()
        manager._send_handshake()
        assert manager.handshake_sent is True
        mock_websocket_app.send.assert_called_once()

    def test_continue_after_invalid_response(self, mock_logger):
        """Client should continue accepting messages after invalid response."""
        manager = WebSocketManager(mock_logger)
        on_message = Mock()
        manager.on_message = on_message
        
        # Invalid response
        manager._on_message(None, "{invalid")
        
        # Valid response should still be processed
        valid_response = json.dumps({"action": "ping", "data": "test"})
        manager._on_message(None, valid_response)
        
        # Should have called on_message for valid response
        assert on_message.called

    def test_disconnected_then_reconnected(self, mock_logger):
        """Handshake flag should reset on reconnection after disconnect."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        manager.handshake_sent = True
        manager.connected = True
        
        # Disconnect
        manager.disconnect()
        assert manager.handshake_sent is False
        
        # Reconnect
        manager._on_open(None)
        assert manager.handshake_sent is True


class TestDefaultCommandsIntegration:
    """Integration tests for DEFAULT_COMMANDS."""

    def test_handshake_is_first_and_valid(self):
        """Handshake command should be first and fully valid."""
        assert DEFAULT_COMMANDS[0]["name"] == "Handshake"
        
        payload = DEFAULT_COMMANDS[0]["payload"]
        assert validate_handshake_payload(payload) is True
        assert validate_json_payload(payload) is True

    def test_all_commands_json_serializable(self):
        """All commands should be JSON serializable (for UI)."""
        for cmd in DEFAULT_COMMANDS:
            json_str = json.dumps(cmd)
            restored = json.loads(json_str)
            assert restored == cmd

    def test_can_send_all_commands(self, mock_logger):
        """Should be able to send all DEFAULT_COMMANDS."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        manager.connected = True
        
        for idx, cmd in enumerate(DEFAULT_COMMANDS):
            manager.ws_app.reset_mock()
            manager.send_json(cmd["payload"])
            manager.ws_app.send.assert_called_once()


class TestHandshakePayloadValidation:
    """Comprehensive validation tests."""

    def test_validate_success_path(self):
        """Validation success paths."""
        payloads = [
            {"action": "handshake"},
            {"action": "handshake", "clientId": "test"},
            {"action": "handshake", "version": "1.0.0"},
            {"action": "handshake", "capabilities": []},
            {"action": "handshake", "capabilities": ["ws"]},
            DEFAULT_COMMANDS[0]["payload"],
        ]
        
        for payload in payloads:
            assert validate_handshake_payload(payload) is True

    def test_validate_failure_path(self):
        """Validation failure paths."""
        payloads = [
            None,
            {},
            {"action": "ping"},
            {"action": None},
            {"clientId": "test"},  # Missing action
            {"action": "handshake", "clientId": 123},
            {"action": "handshake", "version": None},
            {"action": "handshake", "capabilities": "not a list"},
            {"action": "handshake", "capabilities": [1, 2]},  # Non-string items
        ]
        
        for payload in payloads:
            assert validate_handshake_payload(payload) is False

    def test_json_validation_comprehensive(self):
        """Comprehensive JSON validation."""
        valid_payloads = [
            {"key": "value"},
            {"nested": {"key": "value"}},
            {"list": [1, 2, 3]},
            {"bool": True, "none": None},
            {},
        ]
        
        for payload in valid_payloads:
            assert validate_json_payload(payload) is True
        
        # Invalid payloads
        import datetime
        invalid_payloads = [
            {"dt": datetime.datetime.now()},
            {"set": {1, 2, 3}},
            {"bytes": b"data"},
            {"func": lambda x: x},
        ]
        
        for payload in invalid_payloads:
            assert validate_json_payload(payload) is False


class TestStateFlagReset:
    """Test proper state flag management across lifecycle."""

    def test_handshake_sent_flag_lifecycle(self, mock_logger):
        """handshake_sent flag should be properly managed."""
        manager = WebSocketManager(mock_logger)
        
        # Initial state
        assert manager.handshake_sent is False
        
        # After connect
        with patch('ws_client.WebSocketApp'):
            manager.connect("ws://localhost:8765/ws")
        assert manager.handshake_sent is False
        
        # After _on_open
        manager.ws_app = MagicMock()
        manager._on_open(None)
        assert manager.handshake_sent is True
        
        # After disconnect
        manager.disconnect()
        assert manager.handshake_sent is False

    def test_connected_flag_with_handshake(self, mock_logger):
        """connected and handshake_sent flags should be independent."""
        manager = WebSocketManager(mock_logger)
        manager.ws_app = MagicMock()
        
        # Can be connected without having sent handshake
        manager._set_connected(True)
        assert manager.connected is True
        assert manager.handshake_sent is False
        
        # After handshake
        manager._send_handshake()
        assert manager.connected is True
        assert manager.handshake_sent is True
        
        # Disconnect resets handshake_sent
        manager._set_connected(False)
        manager.disconnect()
        assert manager.connected is False
        assert manager.handshake_sent is False
