from __future__ import annotations

import socket
import telnetlib
import time
import uuid
from dataclasses import dataclass, field
from typing import Any


PROMPT_MARKERS = (b">", b"]", b":", b"#")


@dataclass
class TelnetSession:
    session_id: str
    host: str
    port: int
    name: str
    tn: telnetlib.Telnet
    created_at: float = field(default_factory=time.time)
    last_output: str = ""


class TelnetManager:
    def __init__(self) -> None:
        self.sessions: dict[str, TelnetSession] = {}

    def scan_ports(self, host: str, start: int, end: int, timeout_ms: int = 250) -> dict[str, Any]:
        open_ports: list[int] = []
        for port in range(start, end + 1):
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(max(timeout_ms, 50) / 1000)
            try:
                if sock.connect_ex((host, port)) == 0:
                    open_ports.append(port)
            finally:
                sock.close()
        return {"host": host, "start": start, "end": end, "openPorts": open_ports, "count": len(open_ports)}

    def connect(
        self,
        host: str,
        port: int,
        name: str | None = None,
        username: str | None = None,
        password: str | None = None,
        timeout_ms: int = 8000,
    ) -> dict[str, Any]:
        timeout = max(timeout_ms, 1000) / 1000
        tn = telnetlib.Telnet(host, port, timeout=timeout)
        time.sleep(0.2)
        output = self._read_available(tn, wait_ms=700)
        lowered = output.lower()
        if "username" in lowered and username:
            tn.write(username.encode("ascii", errors="ignore") + b"\n")
            output += self._read_available(tn, wait_ms=300)
        if "password" in output.lower() and password:
            tn.write(password.encode("ascii", errors="ignore") + b"\n")
            output += self._read_available(tn, wait_ms=800)
        session_id = str(uuid.uuid4())
        session = TelnetSession(session_id=session_id, host=host, port=port, name=name or f"{host}:{port}", tn=tn)
        session.last_output = output
        self.sessions[session_id] = session
        try:
            self.execute(session_id, "screen-length 0 temporary", wait_ms=500)
        except Exception:
            pass
        return {
            "success": True,
            "sessionId": session_id,
            "host": host,
            "port": port,
            "name": session.name,
            "initialOutput": output,
        }

    def execute(self, session_id: str, command: str, wait_ms: int = 1000) -> dict[str, Any]:
        session = self._session(session_id)
        session.tn.write(command.encode("gbk", errors="ignore") + b"\n")
        output = self._read_available(session.tn, wait_ms=wait_ms)
        session.last_output = output
        return {"success": True, "sessionId": session_id, "name": session.name, "command": command, "output": output}

    def apply_config(self, session_id: str, commands: str | list[str], wait_ms: int = 350) -> dict[str, Any]:
        if isinstance(commands, str):
            command_list = [line.rstrip() for line in commands.splitlines() if line.strip()]
        else:
            command_list = [str(line).rstrip() for line in commands if str(line).strip()]
        outputs: list[dict[str, str]] = []
        for command in command_list:
            result = self.execute(session_id, command, wait_ms=wait_ms)
            outputs.append({"command": command, "output": str(result["output"])})
        return {"success": True, "sessionId": session_id, "commandsSent": len(command_list), "outputs": outputs[-10:]}

    def list_sessions(self) -> dict[str, Any]:
        return {
            "success": True,
            "count": len(self.sessions),
            "sessions": [
                {
                    "sessionId": s.session_id,
                    "name": s.name,
                    "host": s.host,
                    "port": s.port,
                    "createdAt": s.created_at,
                    "lastOutput": s.last_output[-500:],
                }
                for s in self.sessions.values()
            ],
        }

    def disconnect(self, session_id: str) -> dict[str, Any]:
        session = self._session(session_id)
        try:
            session.tn.close()
        finally:
            self.sessions.pop(session_id, None)
        return {"success": True, "sessionId": session_id, "message": "Disconnected"}

    def _session(self, session_id: str) -> TelnetSession:
        if session_id not in self.sessions:
            raise ValueError(f"Unknown Telnet session: {session_id}")
        return self.sessions[session_id]

    def _read_available(self, tn: telnetlib.Telnet, wait_ms: int = 1000) -> str:
        deadline = time.time() + max(wait_ms, 50) / 1000
        chunks: list[bytes] = []
        while time.time() < deadline:
            try:
                data = tn.read_very_eager()
            except EOFError:
                break
            if data:
                chunks.append(data)
                if data.rstrip().endswith(PROMPT_MARKERS):
                    break
            time.sleep(0.05)
        return b"".join(chunks).decode("gbk", errors="replace")
