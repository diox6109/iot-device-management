from datetime import datetime
import json


DEFAULT_COMMANDS = [
    {
        "name": "Handshake",
        "payload": {
            "action": "handshake",
            "clientId": "tkinter-client-001",
            "version": "1.0.0",
            "capabilities": ["websocket", "http", "json"],
        },
    },
    {
        "name": "Ping",
        "payload": {
            "action": "ping",
            "timestamp": "2026-03-27T12:00:00Z",
        },
    },
    {
        "name": "Login",
        "payload": {
            "action": "login",
            "username": "demo_user",
            "token": "replace-me",
        },
    },
    {
        "name": "Subscribe",
        "payload": {
            "action": "subscribe",
            "channel": "events",
        },
    },
    {
        "name": "Echo",
        "payload": {
            "action": "echo",
            "message": "hello from tkinter client",
        },
    },
    {
        "name": "HTTP POST sample",
        "payload": {
            "method": "POST",
            "path": "/api/commands",
            "headers": {
                "Content-Type": "application/json",
            },
            "body": {
                "action": "status",
            },
            "timeout": 10,
        },
    },
]


def validate_handshake_payload(payload: dict) -> bool:
    """Validate handshake message against schema.
    
    Required fields: action
    Optional fields: clientId, version, capabilities
    """
    if not isinstance(payload, dict):
        return False
    
    action = payload.get("action")
    if action != "handshake":
        return False
    
    # Validate optional fields if present
    if "clientId" in payload and not isinstance(payload["clientId"], str):
        return False
    
    if "version" in payload and not isinstance(payload["version"], str):
        return False
    
    if "capabilities" in payload:
        caps = payload["capabilities"]
        if not isinstance(caps, list) or not all(isinstance(c, str) for c in caps):
            return False
    
    return True


class AppLogger:
    def __init__(self, callback) -> None:
        self.callback = callback

    def log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.callback(f"[{timestamp}] {message}\n")


def validate_json_payload(payload: dict) -> bool:
    """Validate that a payload can be serialized to JSON."""
    try:
        json.dumps(payload)
        return True
    except (TypeError, ValueError):
        return False
