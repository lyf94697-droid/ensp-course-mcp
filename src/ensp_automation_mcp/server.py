from __future__ import annotations

import argparse
import json
import telnetlib
import time
from typing import Any

import mcp.types as mcp_types
from mcp.server import Server
from mcp.server.stdio import stdio_server

from .campus import build_config_set, build_plan, generate_project, verification_plan
from .standard import (
    build_standard_config_set,
    build_standard_plan,
    generate_standard_project,
    standard_port_order,
    standard_verification_plan,
)
from .telnet_client import TelnetManager
from .tools import TOOLS, TOOLS_BY_NAME


PORT_ORDER = [
    "AR-ISP",
    "AR-EDGE",
    "AR-CORE-A",
    "AR-CORE-B",
    "LSW-CORE1",
    "LSW-CORE2",
    "LSW-SERVER",
    "LSW-MGMT",
    "LSW-TEACH-DIST",
    "LSW-STU-DIST",
    "LSW-LAB-DIST",
    "LSW-GUEST-DIST",
    "LSW-TEA-ACC1",
    "LSW-TEA-ACC2",
    "LSW-STU-ACC1",
    "LSW-LAB-ACC1",
    "LSW-MGMT-ACC",
    "LSW-STU-ACC2",
    "LSW-WIFI-ACC",
    "LSW-IOT-ACC",
]

SHOWCASE_PORT_ORDER = PORT_ORDER

TOP_LEVEL_PREFIXES = (
    "sysname ",
    "undo info-center",
    "stp mode",
    "dhcp enable",
    "ip pool ",
    "acl number ",
    "interface ",
    "ospf ",
    "ip route-static ",
    "vlan batch ",
    "vlan ",
    "user-interface ",
)


def _text(payload: Any) -> list[mcp_types.TextContent]:
    if isinstance(payload, str):
        body = payload
    else:
        body = json.dumps(payload, ensure_ascii=False, indent=2, default=str)
    return [mcp_types.TextContent(type="text", text=body)]


def _args(arguments: Any) -> dict[str, Any]:
    if arguments is None:
        return {}
    if not isinstance(arguments, dict):
        raise ValueError("tool arguments must be a JSON object")
    return arguments


def _int(args: dict[str, Any], key: str, default: int) -> int:
    try:
        return int(args.get(key, default))
    except (TypeError, ValueError):
        return default


def _bool(args: dict[str, Any], key: str, default: bool) -> bool:
    value = args.get(key, default)
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _template(args: dict[str, Any]) -> str:
    value = str(args.get("template") or "showcase").strip().lower()
    if value in {"complex", "full", "showcase"}:
        return "showcase"
    if value in {"standard", "std"}:
        return "standard"
    raise ValueError("template must be one of: showcase, standard")


def _template_port_order(template: str) -> list[str]:
    if template == "standard":
        return standard_port_order()
    return SHOWCASE_PORT_ORDER


def _template_config_set(template: str) -> dict[str, Any]:
    if template == "standard":
        return build_standard_config_set()
    return build_config_set()


def _campus_port_map(base_port: int, template: str) -> dict[str, int]:
    return {name: base_port + index for index, name in enumerate(_template_port_order(template))}


def _vrp_cli_lines(config: str) -> list[str]:
    lines: list[str] = []
    for raw in config.splitlines():
        stripped = raw.strip()
        if not stripped or stripped == "#" or stripped.startswith("[") or stripped == "return":
            continue
        if stripped.startswith(TOP_LEVEL_PREFIXES):
            lines.extend(["return", "system-view", stripped])
        else:
            lines.append(stripped)
    lines.append("return")
    return lines


def _read_telnet(tn: telnetlib.Telnet, wait_ms: int) -> str:
    time.sleep(max(wait_ms, 20) / 1000)
    try:
        return tn.read_very_eager().decode("gbk", errors="replace")
    except EOFError:
        return "<EOF>"


def _send_telnet(tn: telnetlib.Telnet, command: str, wait_ms: int) -> str:
    tn.write(command.encode("gbk", errors="ignore") + b"\n")
    return _read_telnet(tn, wait_ms)


def _batch_apply_campus(host: str, base_port: int, wait_ms: int, template: str) -> dict[str, Any]:
    port_map = _campus_port_map(base_port, template)
    results: list[dict[str, Any]] = []
    for item in _template_config_set(template)["configs"]:
        device_name = str(item["deviceName"])
        port = port_map[device_name]
        bad: list[dict[str, str]] = []
        try:
            tn = telnetlib.Telnet(host, port, timeout=5)
            _send_telnet(tn, "", 200)
            for command in _vrp_cli_lines(str(item["commands"])):
                output = _send_telnet(tn, command, wait_ms)
                if any(token in output for token in ("Wrong parameter", "Incomplete command", "Unrecognized command")):
                    bad.append({"command": command, "output": output[-240:]})
            _send_telnet(tn, "display current-configuration | include sysname", 500)
            verify = _send_telnet(tn, "", 500)
            tn.close()
            results.append({"deviceName": device_name, "port": port, "success": not bad, "bad": bad, "verify": verify[-240:]})
        except Exception as exc:  # noqa: BLE001
            results.append({"deviceName": device_name, "port": port, "success": False, "error": str(exc)})
    return {
        "success": all(result.get("success") for result in results),
        "template": template,
        "configured": sum(1 for result in results if result.get("success")),
        "total": len(results),
        "results": results,
    }


def _batch_save_campus(host: str, base_port: int, template: str) -> dict[str, Any]:
    port_map = _campus_port_map(base_port, template)
    results: list[dict[str, Any]] = []
    for device_name, port in port_map.items():
        try:
            tn = telnetlib.Telnet(host, port, timeout=5)
            _send_telnet(tn, "", 150)
            out = _send_telnet(tn, "save", 700)
            if any(token in out.lower() for token in ("continue", "(y/n)", "[y/n]", "sure")):
                out += _send_telnet(tn, "y", 1500)
            tn.close()
            results.append({"deviceName": device_name, "port": port, "success": True, "output": out[-240:]})
        except Exception as exc:  # noqa: BLE001
            results.append({"deviceName": device_name, "port": port, "success": False, "error": str(exc)})
    return {
        "success": all(result.get("success") for result in results),
        "template": template,
        "saved": sum(1 for result in results if result.get("success")),
        "total": len(results),
        "results": results,
    }


def build_server() -> Server:
    app = Server("ensp-automation-mcp")
    telnet = TelnetManager()

    @app.list_tools()
    async def list_tools() -> list[mcp_types.Tool]:
        return [
            mcp_types.Tool(
                name=tool["name"],
                description=tool["description"],
                inputSchema=tool["inputSchema"],
            )
            for tool in TOOLS
        ]

    @app.call_tool()
    async def call_tool(name: str, arguments: Any) -> list[mcp_types.TextContent]:
        if name not in TOOLS_BY_NAME:
            raise ValueError(f"Unknown tool: {name}")
        args = _args(arguments)
        if name == "ensp_getCampusPlan":
            template = _template(args)
            plan = build_standard_plan() if template == "standard" else build_plan()
            return _text({"success": True, "template": template, "plan": plan})
        if name == "ensp_generateCampusProject":
            template = _template(args)
            if template == "standard":
                result = generate_standard_project(
                    output_dir=str(args.get("outputDir") or r"E:\mc\ENSP_Campus_Standard_MCP"),
                    project_name=str(args.get("projectName") or "Campus_Standard_eNSP"),
                    overwrite=_bool(args, "overwrite", True),
                )
            else:
                result = generate_project(
                    output_dir=str(args.get("outputDir") or r"E:\mc\ENSP_Campus_MCP"),
                    project_name=str(args.get("projectName") or "Campus_eNSP_MCP"),
                    overwrite=_bool(args, "overwrite", True),
                )
            return _text(result)
        if name == "ensp_generateCampusConfigs":
            template = _template(args)
            return _text({"success": True, "template": template, "configSet": _template_config_set(template)})
        if name == "ensp_getVerificationPlan":
            template = _template(args)
            plan = standard_verification_plan() if template == "standard" else verification_plan()
            return _text({"success": True, "template": template, "verificationPlan": plan})
        if name == "ensp_scanTelnetPorts":
            result = telnet.scan_ports(
                host=str(args.get("host") or "127.0.0.1"),
                start=_int(args, "startPort", 2000),
                end=_int(args, "endPort", 2050),
                timeout_ms=_int(args, "timeoutMs", 250),
            )
            return _text({"success": True, "scan": result})
        if name == "ensp_telnetConnect":
            result = telnet.connect(
                host=str(args.get("host") or "127.0.0.1"),
                port=_int(args, "port", 23),
                name=str(args.get("name") or "") or None,
                username=str(args.get("username") or "") or None,
                password=str(args.get("password") or "") or None,
                timeout_ms=_int(args, "timeoutMs", 8000),
            )
            return _text(result)
        if name == "ensp_telnetExecute":
            result = telnet.execute(
                session_id=str(args["sessionId"]),
                command=str(args["command"]),
                wait_ms=_int(args, "waitMs", 1000),
            )
            return _text(result)
        if name == "ensp_telnetApplyConfig":
            result = telnet.apply_config(
                session_id=str(args["sessionId"]),
                commands=args["commands"],
                wait_ms=_int(args, "waitMs", 350),
            )
            return _text(result)
        if name == "ensp_applyCampusConfigsByPortRange":
            template = _template(args)
            result = _batch_apply_campus(
                host=str(args.get("host") or "127.0.0.1"),
                base_port=_int(args, "basePort", 2000),
                wait_ms=_int(args, "waitMs", 40),
                template=template,
            )
            return _text(result)
        if name == "ensp_saveCampusConfigsByPortRange":
            template = _template(args)
            result = _batch_save_campus(
                host=str(args.get("host") or "127.0.0.1"),
                base_port=_int(args, "basePort", 2000),
                template=template,
            )
            return _text(result)
        if name == "ensp_telnetListSessions":
            return _text(telnet.list_sessions())
        if name == "ensp_telnetDisconnect":
            return _text(telnet.disconnect(str(args["sessionId"])))
        raise ValueError(f"Unhandled tool: {name}")

    return app


async def _run() -> None:
    app = build_server()
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options(),
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="eNSP automation MCP server")
    parser.parse_args()
    import asyncio

    asyncio.run(_run())


if __name__ == "__main__":
    main()
