import base64
import json
import socket
from typing import Any


class MaxBridgeError(Exception):
    """Raised when communication with 3ds Max fails or MAXScript throws an error."""


class MaxBridgeClient:
    def __init__(self, host: str = "127.0.0.1", port: int = 9876, timeout: float = 15.0):
        self.host = host
        self.port = port
        self.timeout = timeout

    def execute_maxscript(self, script: str) -> str:
        """
        Encodes a MAXScript payload in Base64, sends it over TCP to 3ds Max,
        and returns the parsed execution result string.
        """
        encoded_payload = base64.b64encode(script.encode("utf-8")).decode("ascii") + "\n"

        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
                sock.sendall(encoded_payload.encode("utf-8"))

                chunks: list[bytes] = []
                while True:
                    data = sock.recv(4096)
                    if not data:
                        break
                    chunks.append(data)
                    if b"\n" in data:
                        break

                raw_response = b"".join(chunks).decode("utf-8").strip()
        except (ConnectionRefusedError, TimeoutError, OSError) as exc:
            raise MaxBridgeError(
                f"Could not connect to 3ds Max at {self.host}:{self.port}. "
                "Make sure 'mcp_listener.ms' is running and 'Start Server' is clicked."
            ) from exc

        if not raw_response:
            raise MaxBridgeError("Empty response received from 3ds Max listener.")

        try:
            payload: dict[str, Any] = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            raise MaxBridgeError(f"Invalid JSON from 3ds Max: {raw_response}") from exc

        if payload.get("status") != "ok":
            raise MaxBridgeError(f"MAXScript Runtime Error: {payload.get('result', 'Unknown error')}")

        return str(payload.get("result", ""))

    def ping(self) -> bool:
        """Checks if 3ds Max is alive and responsive."""
        res = self.execute_maxscript("maxVersion()")
        return bool(res)
      
