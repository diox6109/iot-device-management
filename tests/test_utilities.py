"""Unit tests for utilities.py - validation functions and constants."""

import pytest
import json
from utilities import (
    validate_handshake_payload,
    validate_json_payload,
    DEFAULT_COMMANDS,
)


class TestValidateHandshakePayload:
    """Test suite for validate_handshake_payload() function."""

    def test_valid_handshake_payload(self, sample_handshake_payload):
        """Validate a well-formed handshake payload."""
        assert validate_handshake_payload(sample_handshake_payload) is True

    def test_valid_handshake_with_all_fields(self):
        """Validate handshake with all optional fields present."""
        payload = {
            "action": "handshake",
            "clientId": "test-client",
            "version": "2.0.0",
            "capabilities": ["websocket", "http"],
        }
        assert validate_handshake_payload(payload) is True

    def test_valid_handshake_with_empty_capabilities(self):
        """Validate handshake with empty capabilities list."""
        payload = {
            "action": "handshake",
            "clientId": "test-client",
            "capabilities": [],
        }
        assert validate_handshake_payload(payload) is True

    def test_valid_handshake_minimal(self):
        """Validate handshake with only required action field."""
        payload = {"action": "handshake"}
        assert validate_handshake_payload(payload) is True

    def test_invalid_payload_not_dict(self):
        """Reject payload that is not a dictionary."""
        assert validate_handshake_payload("not a dict") is False
        assert validate_handshake_payload([1, 2, 3]) is False
        assert validate_handshake_payload(None) is False
        assert validate_handshake_payload(123) is False

    def test_invalid_payload_wrong_action(self):
        """Reject payload with incorrect action value."""
        payload = {
            "action": "ping",  # Wrong action
            "clientId": "test-client",
        }
        assert validate_handshake_payload(payload) is False

    def test_invalid_payload_missing_action(self):
        """Reject payload missing action field."""
        payload = {
            "clientId": "test-client",
            "version": "1.0.0",
        }
        assert validate_handshake_payload(payload) is False

    def test_invalid_payload_action_none(self):
        """Reject payload with None action."""
        payload = {
            "action": None,
            "clientId": "test-client",
        }
        assert validate_handshake_payload(payload) is False

    def test_invalid_clientid_not_string(self):
        """Reject payload with non-string clientId."""
        payload = {
            "action": "handshake",
            "clientId": 12345,  # Should be string
        }
        assert validate_handshake_payload(payload) is False

    def test_invalid_version_not_string(self):
        """Reject payload with non-string version."""
        payload = {
            "action": "handshake",
            "version": 1.5,  # Should be string
        }
        assert validate_handshake_payload(payload) is False

    def test_invalid_capabilities_not_list(self):
        """Reject payload with non-list capabilities."""
        payload = {
            "action": "handshake",
            "capabilities": "websocket",  # Should be list
        }
        assert validate_handshake_payload(payload) is False

    def test_invalid_capabilities_with_non_string_items(self):
        """Reject capabilities list containing non-string items."""
        payload = {
            "action": "handshake",
            "capabilities": ["websocket", 123, "http"],  # 123 is not string
        }
        assert validate_handshake_payload(payload) is False

    def test_valid_handshake_with_unicode_clientid(self):
        """Validate handshake with Unicode characters in clientId."""
        payload = {
            "action": "handshake",
            "clientId": "client-日本語-001",
            "version": "1.0.0",
        }
        assert validate_handshake_payload(payload) is True

    def test_valid_handshake_with_unicode_version(self):
        """Validate handshake with Unicode in version."""
        payload = {
            "action": "handshake",
            "version": "v1.0-测试",
        }
        assert validate_handshake_payload(payload) is True

    def test_valid_handshake_with_special_characters(self):
        """Validate handshake with special characters in clientId."""
        payload = {
            "action": "handshake",
            "clientId": "client-!@#$%^&*()",
        }
        assert validate_handshake_payload(payload) is True

    def test_handshake_payload_with_extra_fields(self):
        """Validate handshake payload ignores extra fields."""
        payload = {
            "action": "handshake",
            "clientId": "test-client",
            "extra_field": "should be ignored",
            "another_field": 123,
        }
        assert validate_handshake_payload(payload) is True


class TestValidateJsonPayload:
    """Test suite for validate_json_payload() function."""

    def test_valid_dict_payload(self, sample_ping_payload):
        """Validate a serializable dict payload."""
        assert validate_json_payload(sample_ping_payload) is True

    def test_valid_nested_dict(self):
        """Validate nested dictionary payload."""
        payload = {
            "action": "complex",
            "nested": {
                "level1": {
                    "level2": ["a", "b", "c"],
                }
            },
        }
        assert validate_json_payload(payload) is True

    def test_valid_payload_with_list(self):
        """Validate payload with list values."""
        payload = {
            "items": [1, 2, 3],
            "names": ["a", "b"],
        }
        assert validate_json_payload(payload) is True

    def test_valid_payload_with_none_values(self):
        """Validate payload with None values (JSON-serializable)."""
        payload = {
            "action": "test",
            "data": None,
        }
        assert validate_json_payload(payload) is True

    def test_valid_payload_with_numeric_types(self):
        """Validate payload with various numeric types."""
        payload = {
            "integer": 42,
            "float": 3.14,
            "negative": -100,
            "zero": 0,
        }
        assert validate_json_payload(payload) is True

    def test_valid_payload_with_bool_values(self):
        """Validate payload with boolean values."""
        payload = {
            "enabled": True,
            "disabled": False,
        }
        assert validate_json_payload(payload) is True

    def test_invalid_payload_with_custom_object(self):
        """Reject payload containing custom Python object."""
        class CustomClass:
            def __init__(self):
                self.value = "test"

        payload = {
            "action": "test",
            "obj": CustomClass(),
        }
        assert validate_json_payload(payload) is False

    def test_invalid_payload_with_set(self):
        """Reject payload containing set (not JSON-serializable)."""
        payload = {
            "action": "test",
            "items": {1, 2, 3},  # set is not JSON-serializable
        }
        assert validate_json_payload(payload) is False

    def test_invalid_payload_with_bytes(self):
        """Reject payload containing bytes (not JSON-serializable by default)."""
        payload = {
            "action": "test",
            "data": b"bytes",
        }
        assert validate_json_payload(payload) is False

    def test_invalid_payload_with_datetime(self):
        """Reject payload containing datetime object."""
        from datetime import datetime
        payload = {
            "action": "test",
            "timestamp": datetime.now(),
        }
        assert validate_json_payload(payload) is False

    def test_invalid_payload_with_function(self):
        """Reject payload containing function reference."""
        payload = {
            "action": "test",
            "callback": lambda x: x,
        }
        assert validate_json_payload(payload) is False

    def test_valid_empty_dict(self):
        """Validate empty dictionary."""
        assert validate_json_payload({}) is True

    def test_valid_payload_with_empty_strings(self):
        """Validate payload with empty strings."""
        payload = {
            "empty": "",
            "action": "test",
        }
        assert validate_json_payload(payload) is True

    def test_valid_payload_with_unicode_strings(self):
        """Validate payload with Unicode strings."""
        payload = {
            "japanese": "こんにちは",
            "chinese": "你好",
            "emoji": "🎉🚀",
        }
        assert validate_json_payload(payload) is True

    def test_roundtrip_json_serialization(self, sample_handshake_payload):
        """Validate payload can be serialized and deserialized."""
        assert validate_json_payload(sample_handshake_payload) is True
        json_str = json.dumps(sample_handshake_payload)
        deserialized = json.loads(json_str)
        assert validate_json_payload(deserialized) is True


class TestDefaultCommands:
    """Test suite for DEFAULT_COMMANDS constant."""

    def test_default_commands_is_list(self):
        """Verify DEFAULT_COMMANDS is a list."""
        assert isinstance(DEFAULT_COMMANDS, list)

    def test_default_commands_not_empty(self):
        """Verify DEFAULT_COMMANDS is not empty."""
        assert len(DEFAULT_COMMANDS) > 0

    def test_handshake_is_first_command(self):
        """Verify handshake is the first command in DEFAULT_COMMANDS."""
        assert DEFAULT_COMMANDS[0]["name"] == "Handshake"
        assert DEFAULT_COMMANDS[0]["payload"]["action"] == "handshake"

    def test_all_commands_have_required_keys(self):
        """Verify all commands have name and payload keys."""
        for command in DEFAULT_COMMANDS:
            assert "name" in command
            assert "payload" in command
            assert isinstance(command["name"], str)
            assert isinstance(command["payload"], dict)

    def test_all_command_payloads_are_json_serializable(self):
        """Verify all command payloads can be serialized to JSON."""
        for command in DEFAULT_COMMANDS:
            assert validate_json_payload(command["payload"]) is True

    def test_handshake_payload_structure(self):
        """Verify handshake payload has expected structure."""
        handshake = DEFAULT_COMMANDS[0]
        payload = handshake["payload"]
        
        assert payload["action"] == "handshake"
        assert "clientId" in payload
        assert "version" in payload
        assert "capabilities" in payload
        assert isinstance(payload["capabilities"], list)

    def test_handshake_payload_validates(self):
        """Verify handshake payload passes validation."""
        handshake = DEFAULT_COMMANDS[0]
        assert validate_handshake_payload(handshake["payload"]) is True

    def test_unique_command_names(self):
        """Verify all commands have unique names."""
        names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
        assert len(names) == len(set(names)), "Duplicate command names found"

    def test_ping_command_exists(self):
        """Verify Ping command exists."""
        names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
        assert "Ping" in names

    def test_login_command_exists(self):
        """Verify Login command exists."""
        names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
        assert "Login" in names

    def test_all_commands_serializable(self):
        """Verify all commands can be serialized to JSON."""
        for command in DEFAULT_COMMANDS:
            json_str = json.dumps(command)
            deserialized = json.loads(json_str)
            assert deserialized["name"] == command["name"]
            assert deserialized["payload"] == command["payload"]
