from __future__ import annotations

from typing import Any


def _schema(properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required or []}


TEMPLATE_PROPERTY = {
    "type": "string",
    "enum": ["showcase", "standard"],
    "default": "showcase",
    "description": "showcase = larger visual topology; standard = smaller defense-friendly topology.",
}


TOOLS: list[dict[str, Any]] = [
    {
        "name": "ensp_getCampusPlan",
        "description": "Return a built-in eNSP campus network example plan: devices, links, VLANs, services, NAT, ACLs.",
        "inputSchema": _schema({"template": TEMPLATE_PROPERTY}),
    },
    {
        "name": "ensp_generateCampusProject",
        "description": "Generate a complete eNSP campus project: .topo, embedded vrpcfg.zip per VRP device, plain configs, service steps, and test plan.",
        "inputSchema": _schema(
            {
                "template": TEMPLATE_PROPERTY,
                "outputDir": {"type": "string", "default": "E:\\\\mc\\\\ENSP_Campus_MCP"},
                "projectName": {"type": "string", "default": "Campus_eNSP_MCP"},
                "overwrite": {"type": "boolean", "default": True},
            }
        ),
    },
    {
        "name": "ensp_generateCampusConfigs",
        "description": "Return all Huawei VRP configs for the selected built-in campus network topology.",
        "inputSchema": _schema({"template": TEMPLATE_PROPERTY}),
    },
    {
        "name": "ensp_getVerificationPlan",
        "description": "Return verification commands, service tests, ACL/NAT tests, and a complete debug case.",
        "inputSchema": _schema({"template": TEMPLATE_PROPERTY}),
    },
    {
        "name": "ensp_scanTelnetPorts",
        "description": "Scan local eNSP device Telnet/console TCP ports, usually 2000-2050 or the range shown by eNSP.",
        "inputSchema": _schema(
            {
                "host": {"type": "string", "default": "127.0.0.1"},
                "startPort": {"type": "integer", "default": 2000},
                "endPort": {"type": "integer", "default": 2050},
                "timeoutMs": {"type": "integer", "default": 250},
            }
        ),
    },
    {
        "name": "ensp_telnetConnect",
        "description": "Connect to one Huawei eNSP VRP device through Telnet/console TCP.",
        "inputSchema": _schema(
            {
                "host": {"type": "string", "default": "127.0.0.1"},
                "port": {"type": "integer"},
                "name": {"type": "string"},
                "username": {"type": "string"},
                "password": {"type": "string"},
                "timeoutMs": {"type": "integer", "default": 8000},
            },
            ["port"],
        ),
    },
    {
        "name": "ensp_telnetExecute",
        "description": "Execute one Huawei VRP command in an existing Telnet session.",
        "inputSchema": _schema(
            {
                "sessionId": {"type": "string"},
                "command": {"type": "string"},
                "waitMs": {"type": "integer", "default": 1000},
            },
            ["sessionId", "command"],
        ),
    },
    {
        "name": "ensp_telnetApplyConfig",
        "description": "Send many Huawei VRP configuration commands to one connected device.",
        "inputSchema": _schema(
            {
                "sessionId": {"type": "string"},
                "commands": {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}]},
                "waitMs": {"type": "integer", "default": 350},
            },
            ["sessionId", "commands"],
        ),
    },
    {
        "name": "ensp_applyCampusConfigsByPortRange",
        "description": "Apply built-in campus VRP configs to eNSP devices by generated default port map. For standard: AR-ISP=2000 through LSW-ACCESS=2003.",
        "inputSchema": _schema(
            {
                "template": TEMPLATE_PROPERTY,
                "host": {"type": "string", "default": "127.0.0.1"},
                "basePort": {"type": "integer", "default": 2000},
                "waitMs": {"type": "integer", "default": 40},
            }
        ),
    },
    {
        "name": "ensp_saveCampusConfigsByPortRange",
        "description": "Send interactive save/y to all generated campus VRP devices by selected template port map.",
        "inputSchema": _schema(
            {
                "template": TEMPLATE_PROPERTY,
                "host": {"type": "string", "default": "127.0.0.1"},
                "basePort": {"type": "integer", "default": 2000},
            }
        ),
    },
    {
        "name": "ensp_telnetListSessions",
        "description": "List active eNSP Telnet sessions.",
        "inputSchema": _schema({}),
    },
    {
        "name": "ensp_telnetDisconnect",
        "description": "Disconnect one eNSP Telnet session.",
        "inputSchema": _schema({"sessionId": {"type": "string"}}, ["sessionId"]),
    },
]

TOOLS_BY_NAME = {tool["name"]: tool for tool in TOOLS}
