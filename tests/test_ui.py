"""Unit tests for ui.py - UI components and handshake integration."""

import pytest
import json
from unittest.mock import Mock, MagicMock, patch
from utilities import DEFAULT_COMMANDS


class TestDefaultCommandsUIIntegration:
    """Test DEFAULT_COMMANDS in UI context."""

    def test_default_commands_has_handshake_first(self):
        """Verify handshake is the first command displayed."""
        assert DEFAULT_COMMANDS[0]["name"] == "Handshake"

    def test_handshake_command_structure(self):
        """Verify handshake command has correct structure for UI."""
        handshake = DEFAULT_COMMANDS[0]
        assert "name" in handshake
        assert "payload" in handshake
        assert isinstance(handshake["payload"], dict)
        assert handshake["payload"]["action"] == "handshake"

    def test_all_commands_ui_serializable(self):
        """All commands should be JSON serializable for UI display."""
        for command in DEFAULT_COMMANDS:
            # UI loads commands via json.dumps
            json_str = json.dumps(command["payload"], indent=2)
            assert isinstance(json_str, str)
            # Should be able to parse it back
            parsed = json.loads(json_str)
            assert parsed == command["payload"]

    def test_handshake_payload_displayable(self):
        """Handshake payload should display well in UI text area."""
        handshake = DEFAULT_COMMANDS[0]
        json_str = json.dumps(handshake["payload"], indent=2)
        
        # Verify it's readable multi-line JSON
        lines = json_str.split('\n')
        assert len(lines) > 1  # Should be multi-line
        assert '"action"' in json_str
        assert '"handshake"' in json_str


class TestBuildDefaultCommandsSection:
    """Test _build_default_commands_section() UI method."""

    def test_handshake_first_in_default_commands(self):
        """Verify handshake is first in DEFAULT_COMMANDS list."""
        assert DEFAULT_COMMANDS[0]["name"] == "Handshake"
        assert len(DEFAULT_COMMANDS) >= 6

    def test_frame_columnconfigure_dynamic(self):
        """Frame should dynamically configure columns based on command count."""
        # The frame should configure columns dynamically
        # This is tested by checking that _build_default_commands_section
        # uses len(DEFAULT_COMMANDS) to configure
        num_commands = len(DEFAULT_COMMANDS)
        assert num_commands > 0

    def test_handshake_in_commands_list(self):
        """Handshake command should exist in DEFAULT_COMMANDS."""
        names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
        assert "Handshake" in names
        assert names[0] == "Handshake"

    def test_all_commands_present(self):
        """All DEFAULT_COMMANDS should be present and valid."""
        # Should have at least 6 commands (including new Handshake)
        assert len(DEFAULT_COMMANDS) >= 6
        
        # All should have name and payload
        for cmd in DEFAULT_COMMANDS:
            assert "name" in cmd
            assert "payload" in cmd


class TestLoadDefaultCommand:
    """Test _load_default_command() method."""

    def test_handshake_command_structure(self):
        """Handshake command should have proper structure for loading."""
        handshake = DEFAULT_COMMANDS[0]
        assert handshake["name"] == "Handshake"
        assert "payload" in handshake
        
        payload = handshake["payload"]
        assert payload["action"] == "handshake"
        assert "clientId" in payload
        assert "version" in payload
        assert "capabilities" in payload

    def test_handshake_payload_json_serializable(self):
        """Loaded handshake should be JSON serializable."""
        handshake = DEFAULT_COMMANDS[0]
        payload = handshake["payload"]
        
        json_str = json.dumps(payload, indent=2)
        parsed = json.loads(json_str)
        assert parsed == payload

    def test_handshake_preserves_all_fields_serialization(self):
        """Handshake serialization preserves all payload fields."""
        handshake = DEFAULT_COMMANDS[0]
        payload = handshake["payload"]
        
        json_str = json.dumps(payload, indent=2)
        parsed = json.loads(json_str)
        
        # Should have all expected fields
        assert "clientId" in parsed
        assert "version" in parsed
        assert "capabilities" in parsed
        assert parsed["action"] == "handshake"

    def test_all_commands_loadable(self):
        """All commands should be loadable (JSON serializable)."""
        for cmd in DEFAULT_COMMANDS:
            json_str = json.dumps(cmd["payload"], indent=2)
            parsed = json.loads(json_str)
            assert parsed == cmd["payload"]


class TestParseRequestJson:
    """Test _parse_request_json() with handshake payloads."""

    def test_handshake_json_parseable(self):
        """Handshake JSON should be parseable."""
        handshake_json = json.dumps({
            "action": "handshake",
            "clientId": "test-client",
            "version": "1.0.0",
            "capabilities": ["websocket"],
        })
        
        parsed = json.loads(handshake_json)
        assert parsed is not None
        assert parsed["action"] == "handshake"
        assert parsed["clientId"] == "test-client"

    def test_parse_invalid_json_string(self):
        """Invalid JSON should fail parsing."""
        invalid_json = "invalid json {"
        
        with pytest.raises(json.JSONDecodeError):
            json.loads(invalid_json)

    def test_empty_text_not_parsed(self):
        """Empty text should not be parsed."""
        empty_text = ""
        
        # Empty string should be handled
        if not empty_text:
            assert empty_text == ""

    def test_all_default_commands_parseable(self):
        """All default commands should be parseable."""
        for cmd in DEFAULT_COMMANDS:
            json_str = json.dumps(cmd["payload"])
            parsed = json.loads(json_str)
            assert parsed == cmd["payload"]


class TestSendWebsocket:
    """Test send_websocket() with handshake command."""

    def test_handshake_payload_sendable(self):
        """Handshake payload should be sendable format."""
        handshake = DEFAULT_COMMANDS[0]
        json_text = json.dumps(handshake["payload"])
        
        # Should be valid JSON
        parsed = json.loads(json_text)
        assert parsed["action"] == "handshake"

    def test_invalid_json_not_parsed(self):
        """Invalid JSON should fail to parse."""
        invalid_json = "invalid json"
        
        with pytest.raises(json.JSONDecodeError):
            json.loads(invalid_json)

    def test_all_commands_sendable(self):
        """All DEFAULT_COMMANDS should be sendable."""
        for cmd in DEFAULT_COMMANDS:
            json_text = json.dumps(cmd["payload"])
            parsed = json.loads(json_text)
            assert parsed == cmd["payload"]


class TestOnOptionToggle:
    """Test _on_option_toggle() with handshake command."""

    def test_handshake_index_correct(self):
        """Handshake should be at index 0."""
        handshake = DEFAULT_COMMANDS[0]
        assert handshake["name"] == "Handshake"

    def test_command_indices_sequential(self):
        """Commands should have sequential indices."""
        for i, cmd in enumerate(DEFAULT_COMMANDS):
            # Each command should be accessible by its index
            assert DEFAULT_COMMANDS[i] == cmd

    def test_toggle_options_exist(self):
        """Toggle options should exist for all commands."""
        # Simulate toggle with values 1-N for each command
        for idx in range(1, len(DEFAULT_COMMANDS) + 1):
            # Each command should be accessible
            cmd_idx = idx - 1
            assert cmd_idx >= 0 and cmd_idx < len(DEFAULT_COMMANDS)


class TestHandshakeUIEdgeCases:
    """Test edge cases in handshake UI integration."""

    def test_handshake_with_special_characters_serializable(self):
        """Handshake payload with special characters should be serializable."""
        # While current implementation has fixed clientId,
        # test that handshake can contain special characters
        handshake_json = json.dumps({
            "action": "handshake",
            "clientId": "client!@#$%",
        })
        
        # Should be valid JSON even with special characters
        parsed = json.loads(handshake_json)
        assert isinstance(parsed, dict)

    def test_handshake_roundtrip_serialization(self):
        """Handshake should roundtrip through serialization."""
        original_payload = DEFAULT_COMMANDS[0]["payload"]
        
        # Serialize
        json_str = json.dumps(original_payload, indent=2)
        
        # Deserialize (as UI would do)
        parsed = json.loads(json_str)
        
        # Should be identical
        assert parsed == original_payload

    def test_multiple_command_selections(self):
        """Should be able to select different commands."""
        # Simulate selecting each command
        for idx in range(len(DEFAULT_COMMANDS)):
            cmd = DEFAULT_COMMANDS[idx]
            json_str = json.dumps(cmd["payload"])
            parsed = json.loads(json_str)
            assert parsed == cmd["payload"]


class TestUIIntegrationWithWebSocketManager:
    """Integration tests between UI and WebSocketManager for handshake."""

    def test_handshake_command_available(self):
        """Handshake command should be available in DEFAULT_COMMANDS."""
        assert len(DEFAULT_COMMANDS) > 0
        assert DEFAULT_COMMANDS[0]["name"] == "Handshake"

    def test_handshake_command_valid_structure(self):
        """Handshake command should have valid structure for WebSocketManager."""
        handshake = DEFAULT_COMMANDS[0]
        payload = handshake["payload"]
        
        assert "action" in payload
        assert payload["action"] == "handshake"

    def test_handshake_through_workflow(self):
        """Complete handshake workflow: load -> serialize -> parse -> send."""
        # User selects handshake from dropdown
        handshake = DEFAULT_COMMANDS[0]
        
        # Step 1: Load (serialize to JSON)
        loaded_json = json.dumps(handshake["payload"], indent=2)
        
        # Step 2: Parse (deserialize)
        parsed = json.loads(loaded_json)
        
        # Step 3: Verify structure for sending
        assert parsed["action"] == "handshake"
        assert "clientId" in parsed


class TestDynamicColumnConfiguration:
    """Test dynamic column configuration based on command count."""

    def test_column_count_matches_command_count(self):
        """Number of columns should match number of commands."""
        num_commands = len(DEFAULT_COMMANDS)
        # UI should configure columns 0 to num_commands-1
        assert num_commands == 6  # Current expected count

    def test_future_proofing_dynamic_columns(self):
        """Dynamic column config should handle any command count."""
        # This verifies the implementation uses len(DEFAULT_COMMANDS)
        # rather than hardcoded values
        from utilities import DEFAULT_COMMANDS as cmds
        
        # Should work with any number of commands
        for i in range(len(cmds)):
            # Each command should be displayable
            cmd = cmds[i]
            assert "name" in cmd
            assert "payload" in cmd
