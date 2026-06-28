from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from .campus import (
    Device,
    Link,
    anchor,
    config_header,
    device_id,
    endpoint_system_mac,
    pc_settings,
    server_settings,
    slot_xml,
    write_vrp_config,
    xml_attr,
)


STANDARD_VLANS: list[dict[str, Any]] = [
    {"id": 10, "name": "TEACHER", "subnet": "192.168.10.0/24", "gateway": "192.168.10.1"},
    {"id": 20, "name": "STUDENT", "subnet": "192.168.20.0/24", "gateway": "192.168.20.1"},
    {"id": 30, "name": "LAB", "subnet": "192.168.30.0/24", "gateway": "192.168.30.1"},
    {"id": 40, "name": "SERVER", "subnet": "192.168.40.0/24", "gateway": "192.168.40.1"},
    {"id": 50, "name": "MGMT", "subnet": "192.168.50.0/24", "gateway": "192.168.50.1"},
    {"id": 60, "name": "GUEST", "subnet": "192.168.60.0/24", "gateway": "192.168.60.1"},
]


STANDARD_DEVICES: list[Device] = [
    Device("AR-ISP", "AR1220", 820, 80, "isp"),
    Device("AR-EDGE", "AR1220", 820, 240, "edge"),
    Device("LSW-CORE", "S5700", 820, 430, "core_sw"),
    Device("LSW-ACCESS", "S5700", 600, 630, "access_sw"),
    Device(
        "SRV-DNS",
        "Server",
        1110,
        290,
        settings=server_settings(
            1,
            "192.168.40.10",
            "255.255.255.0",
            "192.168.40.1",
            "192.168.40.10",
            [("ftp.campus.local", "192.168.40.30"), ("www.campus.local", "192.168.40.20")],
        ),
    ),
    Device("SRV-WEB", "Server", 1110, 410, settings=server_settings(2, "192.168.40.20", "255.255.255.0", "192.168.40.1")),
    Device("SRV-FTP", "Server", 1110, 530, settings=server_settings(3, "192.168.40.30", "255.255.255.0", "192.168.40.1")),
    Device("PC-ADMIN", "PC", 1110, 650, settings=pc_settings(4, "192.168.50.10", "255.255.255.0", "192.168.50.1", "192.168.40.10")),
    Device("PC-TEACH1", "PC", 320, 820, settings=pc_settings(5, dhcp=True)),
    Device("PC-STUDENT1", "PC", 520, 820, settings=pc_settings(6, dhcp=True)),
    Device("PC-LAB1", "PC", 720, 820, settings=pc_settings(7, dhcp=True)),
    Device("PC-GUEST1", "PC", 920, 820, settings=pc_settings(8, dhcp=True)),
    Device("PC-INTERNET", "PC", 1040, 80, settings=pc_settings(9, "198.51.100.10", "255.255.255.0", "198.51.100.1", "192.168.40.10")),
]


STANDARD_LINKS: list[Link] = [
    Link("AR-ISP", 0, "AR-EDGE", 0),
    Link("AR-ISP", 1, "PC-INTERNET", 0),
    Link("AR-EDGE", 1, "LSW-CORE", 1),
    Link("LSW-CORE", 2, "LSW-ACCESS", 1),
    Link("LSW-CORE", 10, "SRV-DNS", 0),
    Link("LSW-CORE", 11, "SRV-WEB", 0),
    Link("LSW-CORE", 12, "SRV-FTP", 0),
    Link("LSW-CORE", 13, "PC-ADMIN", 0),
    Link("LSW-ACCESS", 10, "PC-TEACH1", 0),
    Link("LSW-ACCESS", 11, "PC-STUDENT1", 0),
    Link("LSW-ACCESS", 12, "PC-LAB1", 0),
    Link("LSW-ACCESS", 13, "PC-GUEST1", 0),
]


def standard_port_order() -> list[str]:
    return ["AR-ISP", "AR-EDGE", "LSW-CORE", "LSW-ACCESS"]


def build_standard_plan() -> dict[str, Any]:
    return {
        "summary": {
            "template": "standard",
            "deviceCount": len(STANDARD_DEVICES),
            "linkCount": len(STANDARD_LINKS),
            "vlanCount": len(STANDARD_VLANS),
            "routing": "Router-on-a-stick inter-VLAN gateways on AR-EDGE; static default route toward AR-ISP",
            "nat": "AR-EDGE performs NAT/PAT toward AR-ISP",
            "acl": ["ACL 3000 blocks student-to-management", "ACL 3001 blocks guest-to-campus"],
        },
        "vlans": STANDARD_VLANS,
        "devices": [device.__dict__ for device in STANDARD_DEVICES],
        "links": [link.__dict__ for link in STANDARD_LINKS],
        "manualServices": [
            "SRV-DNS: DNS On, www.campus.local -> 192.168.40.20, ftp.campus.local -> 192.168.40.30",
            "SRV-WEB: HTTP On",
            "SRV-FTP: FTP On, user ftpuser / cisco",
        ],
    }


def standard_router_config(name: str) -> str:
    if name == "AR-ISP":
        return config_header("AR_ISP") + """
interface GigabitEthernet0/0/0
 description TO_EDGE
 ip address 203.0.113.1 255.255.255.252
#
interface GigabitEthernet0/0/1
 description TO_INTERNET_TEST_HOST
 ip address 198.51.100.1 255.255.255.0
#
ip route-static 192.168.0.0 255.255.0.0 203.0.113.2
#
user-interface con 0
user-interface vty 0 4
#
return
""".lstrip()
    if name == "AR-EDGE":
        return config_header("AR_EDGE") + """
dhcp enable
#
ip pool VLAN10_TEACHER
 gateway-list 192.168.10.1
 network 192.168.10.0 mask 255.255.255.0
 dns-list 192.168.40.10
#
ip pool VLAN20_STUDENT
 gateway-list 192.168.20.1
 network 192.168.20.0 mask 255.255.255.0
 dns-list 192.168.40.10
#
ip pool VLAN30_LAB
 gateway-list 192.168.30.1
 network 192.168.30.0 mask 255.255.255.0
 dns-list 192.168.40.10
#
ip pool VLAN60_GUEST
 gateway-list 192.168.60.1
 network 192.168.60.0 mask 255.255.255.0
 dns-list 192.168.40.10
#
acl number 2000
 rule 5 permit source 192.168.0.0 0.0.255.255
#
acl number 3000
 rule 5 deny ip source 192.168.20.0 0.0.0.255 destination 192.168.50.0 0.0.0.255
 rule 10 permit ip
#
acl number 3001
 rule 1 permit ip source 192.168.60.0 0.0.0.255 destination 192.168.60.1 0.0.0.0
 rule 5 deny ip source 192.168.60.0 0.0.0.255 destination 192.168.0.0 0.0.255.255
 rule 10 permit ip
#
interface GigabitEthernet0/0/0
 description TO_ISP
 ip address 203.0.113.2 255.255.255.252
 nat outbound 2000
#
interface GigabitEthernet0/0/1.10
 dot1q termination vid 10
 ip address 192.168.10.1 255.255.255.0
 arp broadcast enable
 dhcp select global
#
interface GigabitEthernet0/0/1.20
 dot1q termination vid 20
 ip address 192.168.20.1 255.255.255.0
 arp broadcast enable
 dhcp select global
 traffic-filter inbound acl 3000
#
interface GigabitEthernet0/0/1.30
 dot1q termination vid 30
 ip address 192.168.30.1 255.255.255.0
 arp broadcast enable
 dhcp select global
#
interface GigabitEthernet0/0/1.40
 dot1q termination vid 40
 ip address 192.168.40.1 255.255.255.0
 arp broadcast enable
#
interface GigabitEthernet0/0/1.50
 dot1q termination vid 50
 ip address 192.168.50.1 255.255.255.0
 arp broadcast enable
#
interface GigabitEthernet0/0/1.60
 dot1q termination vid 60
 ip address 192.168.60.1 255.255.255.0
 arp broadcast enable
 dhcp select global
 traffic-filter inbound acl 3001
#
ip route-static 0.0.0.0 0.0.0.0 203.0.113.1
#
user-interface con 0
user-interface vty 0 4
#
return
""".lstrip()
    raise ValueError(name)


def standard_switch_config(name: str) -> str:
    trunks_all = "10 20 30 40 50 60"
    lines = [config_header(name.replace("-", "_"))]
    lines.append("vlan batch 10 20 30 40 50 60\n#\n")
    if name == "LSW-CORE":
        for port in (1, 2, 3):
            lines.append(
                f"interface GigabitEthernet0/0/{port}\n"
                " port link-type trunk\n"
                f" port trunk allow-pass vlan {trunks_all}\n"
                "#\n"
            )
        access_ports = {10: "40", 11: "40", 12: "40", 13: "40", 14: "50"}
    elif name == "LSW-ACCESS":
        for port in (1, 2, 3):
            lines.append(
                f"interface GigabitEthernet0/0/{port}\n"
                " port link-type trunk\n"
                f" port trunk allow-pass vlan {trunks_all}\n"
                "#\n"
            )
        access_ports = {10: "10", 11: "10", 12: "20", 13: "30", 14: "60"}
    else:
        raise ValueError(name)
    for port, vlan in access_ports.items():
        lines.append(
            f"interface GigabitEthernet0/0/{port}\n"
            " port link-type access\n"
            f" port default vlan {vlan}\n"
            " stp edged-port enable\n"
            "#\n"
        )
    lines.append("user-interface con 0\nuser-interface vty 0 4\n#\nreturn\n")
    return "".join(lines)


def standard_config_for_device(name: str) -> str | None:
    if name.startswith("AR-"):
        return standard_router_config(name)
    if name.startswith("LSW-"):
        return standard_switch_config(name)
    return None


def build_standard_config_set() -> dict[str, Any]:
    configs = []
    for device in STANDARD_DEVICES:
        cfg = standard_config_for_device(device.name)
        if cfg:
            configs.append({"deviceName": device.name, "deviceId": device_id(device.name), "commands": cfg})
    return {"configs": configs, "total": len(configs)}


def build_standard_topo_xml() -> str:
    positions = {device.name: (device.x, device.y) for device in STANDARD_DEVICES}
    ids = {device.name: device_id(device.name) for device in STANDARD_DEVICES}
    lines: list[str] = ['<?xml version="1.0" encoding="UNICODE" ?>', "<topo>", "    <devices>"]
    com_port = 2000
    for device in STANDARD_DEVICES:
        is_vrp = device.model in {"AR1220", "S5700", "S3700"}
        port = str(com_port) if is_vrp else "0"
        if is_vrp:
            com_port += 1
        bootmode = "0" if is_vrp else "1"
        system_mac = endpoint_system_mac(device)
        system_mac_attr = f' system_mac="{xml_attr(system_mac)}"' if system_mac else ""
        lines.append(
            f'        <dev id="{ids[device.name]}" name="{xml_attr(device.name)}" model="{device.model}" '
            f'settings="{xml_attr(device.settings)}" com_port="{port}" bootmode="{bootmode}" '
            f'cx="{device.x:.6f}" cy="{device.y:.6f}" edit_left="{int(device.x + 27)}" edit_top="{int(device.y + 54)}"'
            f'{system_mac_attr}>'
        )
        lines.append(slot_xml(device.model).rstrip("\n"))
        lines.append("        </dev>")
    lines.append("    </devices>")
    lines.append("    <lines>")
    for link in STANDARD_LINKS:
        sx, sy = anchor(positions[link.src], positions[link.dst])
        tx, ty = anchor(positions[link.dst], positions[link.src])
        lines.append(f'        <line srcDeviceID="{ids[link.src]}" destDeviceID="{ids[link.dst]}">')
        lines.append(
            f'            <interfacePair lineName="{link.line_name}" '
            f'srcIndex="{link.src_index}" srcBoundRectIsMoved="0" srcBoundRect_X="{sx:.6f}" '
            f'srcBoundRect_Y="{sy:.6f}" srcOffset_X="0.000000" srcOffset_Y="0.000000" '
            f'tarIndex="{link.dst_index}" tarBoundRectIsMoved="0" tarBoundRect_X="{tx:.6f}" '
            f'tarBoundRect_Y="{ty:.6f}" tarOffset_X="0.000000" tarOffset_Y="0.000000" />'
        )
        lines.append("        </line>")
    lines.append("    </lines>")
    lines.append("    <shapes>")
    shapes = [
        (1, 1, 15192286, 660, 30, 560, 120),
        (1, 1, 15591143, 650, 190, 620, 330),
        (1, 1, 15254694, 1030, 230, 270, 500),
        (1, 1, 11983542, 250, 580, 800, 300),
    ]
    for shape_type, fill, color, left, top, width, height in shapes:
        lines.append(
            f'        <shape type="{shape_type}" filloption="{fill}" color="{color}" '
            f'upleftcorner="{left},{top}" width="{width}" height="{height}" '
            'startpt="0,0" endpt="0,0" borderStyle="5" borderWidth="1" />'
        )
    lines.append("    </shapes>")
    lines.append("    <txttips>")
    tips = [
        (675, 35, "WAN / Internet: ISP + outside test host"),
        (660, 185, "AR-EDGE: inter-VLAN gateways, DHCP, NAT/PAT, ACLs"),
        (660, 380, "LSW-CORE: trunk to router/access, access ports for servers and admin"),
        (1045, 235, "Server and management zone: VLAN40 + VLAN50"),
        (275, 585, "Access users: VLAN10 teacher / VLAN20 student / VLAN30 lab / VLAN60 guest"),
        (260, 895, "Standard checks: VLAN, trunk, inter-VLAN, static routing, DHCP, DNS/Web/FTP, NAT/PAT, ACL"),
    ]
    for left, top, content in tips:
        right = left + max(100, min(820, 8 * len(content)))
        bottom = top + 20
        lines.append(
            f'        <txttip left="{left}" top="{top}" right="{right}" bottom="{bottom}" '
            f'content="{xml_attr(content)}" fontname="Consolas" fontstyle="0" editsize="100" '
            'txtcolor="-16777216" txtbkcolor="-7278960" charset="1" />'
        )
    lines.append("    </txttips>")
    lines.append("</topo>")
    return "\n".join(lines) + "\n"


def standard_verification_plan() -> dict[str, Any]:
    return {
        "deviceChecks": {
            "AR-EDGE": [
                "display ip interface brief",
                "display ip routing-table",
                "display acl 3000",
                "display acl 3001",
                "display nat session all",
                "display current-configuration | include dhcp",
            ],
            "AR-ISP": ["display ip interface brief", "display ip routing-table"],
            "LSW-CORE": ["display vlan", "display port vlan", "display stp brief"],
            "LSW-ACCESS": ["display vlan", "display port vlan", "display stp brief"],
        },
        "pingTests": [
            {"from": "PC-TEACH1", "to": "192.168.40.10", "expect": "allow", "purpose": "teacher to DNS/server VLAN"},
            {"from": "PC-STUDENT1", "to": "192.168.50.10", "expect": "deny", "purpose": "ACL 3000 student to management"},
            {"from": "PC-STUDENT1", "to": "192.168.40.20", "expect": "allow", "purpose": "student to Web"},
            {"from": "PC-GUEST1", "to": "192.168.40.10", "expect": "deny", "purpose": "ACL 3001 guest to campus"},
            {"from": "PC-GUEST1", "to": "198.51.100.10", "expect": "allow", "purpose": "guest to outside through NAT"},
        ],
        "serviceTests": [
            "DNS: www.campus.local -> 192.168.40.20, ftp.campus.local -> 192.168.40.30",
            "HTTP: open http://www.campus.local",
            "FTP: login ftpuser / cisco to ftp.campus.local",
        ],
        "debugCase": {
            "symptom": "PC-STUDENT1 cannot access PC-ADMIN.",
            "steps": [
                "Check DHCP address and default gateway on PC-STUDENT1.",
                "Run display port vlan on LSW-ACCESS and LSW-CORE.",
                "Run display ip interface brief on AR-EDGE.",
                "Run display acl 3000 and check the deny rule.",
            ],
            "rootCause": "ACL 3000 intentionally blocks VLAN20 student traffic to VLAN50 management.",
            "repairDemo": "Temporarily remove traffic-filter inbound acl 3000 or add a higher-priority permit for one student host.",
        },
    }


def render_standard_test_plan_markdown() -> str:
    return """# eNSP 标准版校园网络验收计划

## 设备检查
- AR-EDGE：`display ip interface brief`、`display ip routing-table`、`display acl 3000`、`display acl 3001`、`display nat session all`
- AR-ISP：`display ip interface brief`、`display ip routing-table`
- LSW-CORE / LSW-ACCESS：`display vlan`、`display port vlan`、`display stp brief`

## 连通性
- PC-TEACH1 获取 DHCP 地址后 ping `192.168.40.10`
- PC-STUDENT1 获取 DHCP 地址后 ping `192.168.40.20`
- PC-GUEST1 ping `198.51.100.10`，用于验证 NAT/PAT 外网访问

## 服务
- DNS：`www.campus.local` 解析到 `192.168.40.20`，`ftp.campus.local` 解析到 `192.168.40.30`
- Web：从教师区或学生区打开 `http://www.campus.local`
- FTP：使用 `ftpuser / cisco` 登录 `ftp.campus.local`

## ACL
- ACL 3000：学生区 `192.168.20.0/24` 禁止访问管理区 `192.168.50.0/24`，允许访问服务器区
- ACL 3001：访客区 `192.168.60.0/24` 禁止访问校园内网 `192.168.0.0/16`，允许访问外网

## 调试案例
- 现象：学生区不能访问管理区
- 排查：地址 -> VLAN -> Trunk -> 网关 -> ACL
- 根因：ACL 3000 按设计拒绝学生区到管理区的访问
- 修复演示：临时移除过滤策略，或增加更高优先级的 permit 规则
"""

def write_standard_docs(out_dir: Path) -> None:
    (out_dir / "service_manual_steps.md").write_text(
        """# eNSP Server 服务手动步骤

如果 eNSP 的 Server 服务没有随工程自动恢复，按下面手动设置：

1. `SRV-DNS`：IP `192.168.40.10/24`，网关 `192.168.40.1`，开启 DNS，添加：
   - `www.campus.local -> 192.168.40.20`
   - `ftp.campus.local -> 192.168.40.30`
2. `SRV-WEB`：IP `192.168.40.20/24`，网关 `192.168.40.1`，DNS `192.168.40.10`，开启 HTTP。
3. `SRV-FTP`：IP `192.168.40.30/24`，网关 `192.168.40.1`，DNS `192.168.40.10`，开启 FTP，添加用户 `ftpuser / cisco`。

网络侧配置已经把三台服务器接入 VLAN40。
""",
        encoding="utf-8",
    )
    (out_dir / "test_plan.md").write_text(render_standard_test_plan_markdown(), encoding="utf-8")
    (out_dir / "topology_plan.json").write_text(json.dumps(build_standard_plan(), ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "verification_plan.json").write_text(json.dumps(standard_verification_plan(), ensure_ascii=False, indent=2), encoding="utf-8")

def generate_standard_project(
    output_dir: str | Path,
    project_name: str = "Campus_Standard_eNSP",
    overwrite: bool = True,
) -> dict[str, Any]:
    out_dir = Path(output_dir).expanduser().resolve()
    if out_dir.exists() and overwrite:
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    topo_name = f"{project_name}.topo" if not project_name.lower().endswith(".topo") else project_name
    topo_path = out_dir / topo_name
    topo_path.write_text(build_standard_topo_xml(), encoding="utf-8", newline="\n")

    configs_dir = out_dir / "configs"
    configs_dir.mkdir(exist_ok=True)
    for item in build_standard_config_set()["configs"]:
        cfg = str(item["commands"])
        device_name = str(item["deviceName"])
        dev_id = str(item["deviceId"])
        write_vrp_config(out_dir / dev_id, cfg)
        (configs_dir / f"{device_name}.cfg").write_text(cfg, encoding="utf-8", newline="\n")

    write_standard_docs(out_dir)
    return {
        "success": True,
        "template": "standard",
        "outputDir": str(out_dir),
        "topoPath": str(topo_path),
        "configsDir": str(configs_dir),
        "deviceCount": len(STANDARD_DEVICES),
        "linkCount": len(STANDARD_LINKS),
        "vlanCount": len(STANDARD_VLANS),
        "configDeviceCount": build_standard_config_set()["total"],
        "manualServiceSteps": str(out_dir / "service_manual_steps.md"),
        "testPlan": str(out_dir / "test_plan.md"),
    }
