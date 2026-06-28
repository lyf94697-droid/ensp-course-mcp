from __future__ import annotations

import math
import shutil
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape


NS = uuid.UUID("8f97ad59-4bc2-4c19-9f7d-2bdac3e0d247")


@dataclass(frozen=True)
class Device:
    name: str
    model: str
    x: int
    y: int
    role: str = ""
    settings: str = ""


@dataclass(frozen=True)
class Link:
    src: str
    src_index: int
    dst: str
    dst_index: int
    line_name: str = "Copper"


VLANS: list[dict[str, Any]] = [
    {"id": 10, "name": "TEACHER", "subnet": "192.168.10.0/24", "gateway": "192.168.10.1"},
    {"id": 20, "name": "STUDENT", "subnet": "192.168.20.0/24", "gateway": "192.168.20.1"},
    {"id": 30, "name": "LAB", "subnet": "192.168.30.0/24", "gateway": "192.168.30.1"},
    {"id": 40, "name": "SERVER", "subnet": "192.168.40.0/24", "gateway": "192.168.40.1"},
    {"id": 50, "name": "MGMT", "subnet": "192.168.50.0/24", "gateway": "192.168.50.1"},
    {"id": 60, "name": "GUEST", "subnet": "192.168.60.0/24", "gateway": "192.168.60.1"},
]


def device_id(name: str) -> str:
    return str(uuid.uuid5(NS, name)).upper()


def mac_for(index: int) -> str:
    return "54-89-98-%02X-%02X-%02X" % (
        (index * 31) & 0xFF,
        (index * 73) & 0xFF,
        (index * 127) & 0xFF,
    )


def pc_settings(
    index: int,
    ip: str = "0.0.0.0",
    mask: str = "0.0.0.0",
    gateway: str = "0.0.0.0",
    dns1: str = "0.0.0.0",
    dhcp: bool = False,
) -> str:
    return (
        f" -simpc_ip {ip} "
        f" -simpc_mask {mask} "
        f" -simpc_gateway {gateway} "
        f" -simpc_mac {mac_for(index)} "
        " -simpc_mc_dstip 0.0.0.0 "
        " -simpc_mc_dstmac 00-00-00-00-00-00 "
        f" -simpc_dns1 {dns1} "
        " -simpc_dns2 0.0.0.0 "
        " -simpc_ipv6 :: "
        " -simpc_prefix 128 "
        " -simpc_gatewayv6 :: "
        f" -simpc_dhcp_state {1 if dhcp else 0} "
        " -simpc_dhcpv6_state 0 "
        " -simpc_dns_auto_state 0 "
        " -simpc_igmp_version 1 "
        " -simpc_group_ip_start 0.0.0.0 "
        " -simpc_src_ip_start 0.0.0.0 "
        " -simpc_group_num 0 "
        " -simpc_group_step 0 "
        " -simpc_src_num 0 "
        " -simpc_src_step 0 "
        " -simpc_type MODE_IS_INCLUDE "
    )


def server_settings(
    index: int,
    ip: str,
    mask: str,
    gateway: str,
    dns1: str = "192.168.40.10",
    dns_records: list[tuple[str, str]] | None = None,
) -> str:
    dnslist = "NULL"
    if dns_records:
        dnslist = "".join(f"_{host}_{address}" for host, address in dns_records)
    return (
        f"-domain 0 -eth {mac_for(index)} "
        f"-ipaddr {ip} "
        f"-ipmask {mask} "
        f"-gateway {gateway} "
        "-ipv6addr 2000::2 "
        "-ipv6gateway 2000::1 "
        "-prefixlen 64 "
        f"-ipv4dns {dns1} "
        "-ipv6dns 3000::1 "
        f"-dnslist {dnslist}"
    )


DEVICES: list[Device] = [
    Device("AR-ISP", "AR1220", 900, 80, "isp"),
    Device("AR-EDGE", "AR1220", 900, 230, "edge"),
    Device("AR-CORE-A", "AR1220", 680, 390, "core_a"),
    Device("AR-CORE-B", "AR1220", 1120, 390, "core_b"),
    Device("LSW-CORE1", "S5700", 680, 550, "core_sw_1"),
    Device("LSW-CORE2", "S5700", 1120, 550, "core_sw_2"),
    Device("LSW-SERVER", "S5700", 300, 560, "server_sw"),
    Device("LSW-MGMT", "S5700", 1450, 560, "mgmt_sw"),
    Device("LSW-TEACH-DIST", "S5700", 370, 760, "dist_teacher"),
    Device("LSW-STU-DIST", "S5700", 720, 760, "dist_student"),
    Device("LSW-LAB-DIST", "S5700", 1080, 760, "dist_lab"),
    Device("LSW-GUEST-DIST", "S5700", 1430, 760, "dist_guest"),
    Device("LSW-TEA-ACC1", "S5700", 240, 960, "acc_teacher_1"),
    Device("LSW-TEA-ACC2", "S5700", 500, 960, "acc_teacher_2"),
    Device("LSW-STU-ACC1", "S5700", 640, 960, "acc_student_1"),
    Device("LSW-LAB-ACC1", "S5700", 820, 960, "acc_lab_1"),
    Device("LSW-MGMT-ACC", "S5700", 1000, 960, "acc_mgmt_1"),
    Device("LSW-STU-ACC2", "S5700", 1180, 960, "acc_student_2"),
    Device("LSW-WIFI-ACC", "S5700", 1360, 960, "acc_guest_1"),
    Device("LSW-IOT-ACC", "S5700", 1540, 960, "acc_guest_2"),
    Device(
        "SRV-DNS",
        "Server",
        130,
        720,
        settings=server_settings(
            1,
            "192.168.40.10",
            "255.255.255.0",
            "192.168.40.1",
            "192.168.40.10",
            [("ftp.campus.local", "192.168.40.30"), ("www.campus.local", "192.168.40.20")],
        ),
    ),
    Device("SRV-WEB", "Server", 130, 560, settings=server_settings(2, "192.168.40.20", "255.255.255.0", "192.168.40.1")),
    Device("SRV-FTP", "Server", 130, 400, settings=server_settings(3, "192.168.40.30", "255.255.255.0", "192.168.40.1")),
    Device("SRV-MON", "Server", 300, 400, settings=server_settings(4, "192.168.50.20", "255.255.255.0", "192.168.50.1")),
    Device("PC-TEACH1", "PC", 210, 1130, settings=pc_settings(5, dhcp=True)),
    Device("PC-TEACH2", "PC", 520, 1130, settings=pc_settings(6, dhcp=True)),
    Device("PC-STUDENT1", "PC", 630, 1130, settings=pc_settings(7, dhcp=True)),
    Device("PC-LAB1", "PC", 830, 1130, settings=pc_settings(8, dhcp=True)),
    Device("PC-MGMT1", "PC", 990, 1130, settings=pc_settings(9, "192.168.50.80", "255.255.255.0", "192.168.50.1", "192.168.40.10")),
    Device("PC-STUDENT2", "PC", 1190, 1130, settings=pc_settings(10, dhcp=True)),
    Device("PC-GUEST1", "PC", 1360, 1130, settings=pc_settings(11, dhcp=True)),
    Device("PC-IOT1", "PC", 1540, 1130, settings=pc_settings(12, "192.168.60.80", "255.255.255.0", "192.168.60.1", "192.168.40.10")),
    Device("PC-ADMIN", "PC", 1540, 700, settings=pc_settings(13, "192.168.50.10", "255.255.255.0", "192.168.50.1", "192.168.40.10")),
    Device("PC-INTERNET", "PC", 1120, 80, settings=pc_settings(14, "198.51.100.10", "255.255.255.0", "198.51.100.1", "192.168.40.10")),
]


LINKS: list[Link] = [
    Link("AR-ISP", 0, "AR-EDGE", 0),
    Link("AR-ISP", 1, "PC-INTERNET", 0),
    Link("AR-EDGE", 1, "AR-CORE-A", 0),
    Link("AR-EDGE", 2, "AR-CORE-B", 0),
    Link("AR-CORE-A", 1, "LSW-CORE1", 1),
    Link("AR-CORE-B", 1, "LSW-CORE2", 1),
    Link("LSW-CORE1", 2, "LSW-CORE2", 2),
    Link("LSW-CORE1", 3, "LSW-CORE2", 3),
    Link("LSW-CORE1", 4, "LSW-SERVER", 1),
    Link("LSW-CORE2", 4, "LSW-SERVER", 2),
    Link("LSW-CORE1", 5, "LSW-MGMT", 1),
    Link("LSW-CORE2", 5, "LSW-MGMT", 2),
    Link("LSW-CORE1", 6, "LSW-TEACH-DIST", 1),
    Link("LSW-CORE2", 6, "LSW-TEACH-DIST", 2),
    Link("LSW-CORE1", 7, "LSW-STU-DIST", 1),
    Link("LSW-CORE2", 7, "LSW-STU-DIST", 2),
    Link("LSW-CORE1", 8, "LSW-LAB-DIST", 1),
    Link("LSW-CORE2", 8, "LSW-LAB-DIST", 2),
    Link("LSW-CORE1", 9, "LSW-GUEST-DIST", 1),
    Link("LSW-CORE2", 9, "LSW-GUEST-DIST", 2),
    Link("LSW-TEACH-DIST", 10, "LSW-TEA-ACC1", 1),
    Link("LSW-TEACH-DIST", 11, "LSW-TEA-ACC2", 1),
    Link("LSW-STU-DIST", 10, "LSW-STU-ACC1", 1),
    Link("LSW-LAB-DIST", 10, "LSW-LAB-ACC1", 1),
    Link("LSW-MGMT", 10, "LSW-MGMT-ACC", 1),
    Link("LSW-STU-DIST", 11, "LSW-STU-ACC2", 1),
    Link("LSW-GUEST-DIST", 10, "LSW-WIFI-ACC", 1),
    Link("LSW-GUEST-DIST", 11, "LSW-IOT-ACC", 1),
    Link("LSW-SERVER", 10, "SRV-DNS", 0),
    Link("LSW-SERVER", 11, "SRV-WEB", 0),
    Link("LSW-SERVER", 12, "SRV-FTP", 0),
    Link("LSW-MGMT", 11, "SRV-MON", 0),
    Link("LSW-MGMT", 12, "PC-ADMIN", 0),
    Link("LSW-TEA-ACC1", 10, "PC-TEACH1", 0),
    Link("LSW-TEA-ACC2", 10, "PC-TEACH2", 0),
    Link("LSW-STU-ACC1", 10, "PC-STUDENT1", 0),
    Link("LSW-LAB-ACC1", 10, "PC-LAB1", 0),
    Link("LSW-MGMT-ACC", 10, "PC-MGMT1", 0),
    Link("LSW-STU-ACC2", 10, "PC-STUDENT2", 0),
    Link("LSW-WIFI-ACC", 10, "PC-GUEST1", 0),
    Link("LSW-IOT-ACC", 10, "PC-IOT1", 0),
]


def role_of(name: str) -> str:
    for device in DEVICES:
        if device.name == name:
            return device.role
    return ""


def slot_xml(model: str) -> str:
    if model == "AR1220":
        return (
            '            <slot number="slot17" isMainBoard="1">\n'
            '                <interface sztype="Ethernet" interfacename="Ethernet" count="2" />\n'
            '                <interface sztype="Ethernet" interfacename="GE" count="4" />\n'
            '                <interface sztype="Serial" interfacename="Serial" count="4" />\n'
            "            </slot>\n"
        )
    if model in {"S5700", "S3700"}:
        return (
            '            <slot number="slot17" isMainBoard="1">\n'
            '                <interface sztype="Ethernet" interfacename="GE" count="24" />\n'
            "            </slot>\n"
        )
    if model in {"PC", "Server", "Client"}:
        return (
            '            <slot number="slot17" isMainBoard="1">\n'
            '                <interface sztype="Ethernet" interfacename="GE" count="1" />\n'
            "            </slot>\n"
        )
    raise ValueError(f"Unknown model: {model}")


def anchor(src: tuple[float, float], dst: tuple[float, float], parallel: int = 0) -> tuple[float, float]:
    sx, sy = src
    dx = dst[0] - sx
    dy = dst[1] - sy
    if dx == 0 and dy == 0:
        return sx, sy
    half_w = 38.0
    half_h = 38.0
    tx = half_w / abs(dx) if dx else float("inf")
    ty = half_h / abs(dy) if dy else float("inf")
    t = min(tx, ty)
    x = sx + dx * t
    y = sy + dy * t
    if parallel:
        length = math.hypot(dx, dy) or 1
        x += (-dy / length) * parallel
        y += (dx / length) * parallel
    return x, y


def xml_attr(value: str) -> str:
    return escape(value, {'"': "&quot;"})


def settings_value(settings: str, key: str) -> str:
    parts = settings.split()
    for index, part in enumerate(parts[:-1]):
        if part == key:
            return parts[index + 1]
    return ""


def endpoint_system_mac(device: Device) -> str:
    if device.model == "PC":
        return settings_value(device.settings, "-simpc_mac")
    if device.model == "Server":
        return settings_value(device.settings, "-eth")
    return ""


def build_plan() -> dict[str, Any]:
    return {
        "summary": {
            "deviceCount": len(DEVICES),
            "linkCount": len(LINKS),
            "vlanCount": len(VLANS),
            "routing": "OSPF area 0 between AR-EDGE, AR-CORE-A, AR-CORE-B; static default on AR-EDGE",
            "nat": "AR-EDGE performs NAT/PAT toward AR-ISP",
            "acl": ["ACL 3000 blocks student-to-management", "ACL 3001 blocks guest-to-campus"],
        },
        "vlans": VLANS,
        "devices": [device.__dict__ for device in DEVICES],
        "links": [link.__dict__ for link in LINKS],
        "manualServices": [
            "SRV-DNS: DNS On, www.campus.local -> 192.168.40.20, ftp.campus.local -> 192.168.40.30",
            "SRV-WEB: HTTP On",
            "SRV-FTP: FTP On, user ftpuser / cisco",
        ],
    }


def config_header(sysname: str) -> str:
    return (
        "[V200R003C00]\n"
        "#\n"
        f" sysname {sysname}\n"
        "#\n"
        " undo info-center enable\n"
        "#\n"
        "stp mode rstp\n"
        "#\n"
    )


def router_config(name: str) -> str:
    if name == "AR-ISP":
        return config_header("AR_ISP") + """
interface GigabitEthernet0/0/0
 ip address 203.0.113.1 255.255.255.252
#
interface GigabitEthernet0/0/1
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
acl number 2000
 rule 5 permit source 192.168.0.0 0.0.255.255
#
interface GigabitEthernet0/0/0
 description TO_ISP
 ip address 203.0.113.2 255.255.255.252
 nat outbound 2000
#
interface GigabitEthernet0/0/1
 description TO_CORE_A
 ip address 10.0.0.1 255.255.255.252
#
vlan 100
#
interface Ethernet0/0/0
 description TO_CORE_B_L2
 port link-type access
 port default vlan 100
#
interface Vlanif100
 description TO_CORE_B
 ip address 10.0.0.5 255.255.255.252
#
ospf 1 router-id 1.1.1.1
 default-route-advertise always
 area 0.0.0.0
  network 10.0.0.0 0.0.0.3
  network 10.0.0.4 0.0.0.3
#
ip route-static 0.0.0.0 0.0.0.0 203.0.113.1
#
user-interface con 0
user-interface vty 0 4
#
return
""".lstrip()
    if name == "AR-CORE-A":
        return config_header("AR_CORE_A") + """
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
acl number 3000
 rule 5 deny ip source 192.168.20.0 0.0.0.255 destination 192.168.50.0 0.0.0.255
 rule 10 permit ip
#
interface GigabitEthernet0/0/0
 description TO_EDGE
 ip address 10.0.0.2 255.255.255.252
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
ospf 1 router-id 2.2.2.2
 area 0.0.0.0
  network 10.0.0.0 0.0.0.3
  network 192.168.10.0 0.0.0.255
  network 192.168.20.0 0.0.0.255
  network 192.168.30.0 0.0.0.255
  network 192.168.40.0 0.0.0.255
#
user-interface con 0
user-interface vty 0 4
#
return
""".lstrip()
    if name == "AR-CORE-B":
        return config_header("AR_CORE_B") + """
dhcp enable
#
ip pool VLAN50_MGMT
 gateway-list 192.168.50.1
 network 192.168.50.0 mask 255.255.255.0
 dns-list 192.168.40.10
#
ip pool VLAN60_GUEST
 gateway-list 192.168.60.1
 network 192.168.60.0 mask 255.255.255.0
 dns-list 192.168.40.10
#
acl number 3001
 rule 1 permit ip source 192.168.60.0 0.0.0.255 destination 192.168.60.1 0.0.0.0
 rule 5 deny ip source 192.168.60.0 0.0.0.255 destination 192.168.0.0 0.0.255.255
 rule 10 permit ip
#
interface GigabitEthernet0/0/0
 description TO_EDGE
 ip address 10.0.0.6 255.255.255.252
#
interface GigabitEthernet0/0/1.50
 dot1q termination vid 50
 ip address 192.168.50.1 255.255.255.0
 arp broadcast enable
 dhcp select global
#
interface GigabitEthernet0/0/1.60
 dot1q termination vid 60
 ip address 192.168.60.1 255.255.255.0
 arp broadcast enable
 dhcp select global
 traffic-filter inbound acl 3001
#
ospf 1 router-id 3.3.3.3
 area 0.0.0.0
  network 10.0.0.4 0.0.0.3
  network 192.168.50.0 0.0.0.255
  network 192.168.60.0 0.0.0.255
#
user-interface con 0
user-interface vty 0 4
#
return
""".lstrip()
    raise ValueError(name)


def switch_config(name: str, role: str) -> str:
    trunks_all = "10 20 30 40 50 60"
    role_vlan = {
        "server_sw": "40",
        "mgmt_sw": "50",
        "dist_teacher": "10",
        "dist_student": "20",
        "dist_lab": "30",
        "dist_guest": "60",
        "acc_teacher_1": "10",
        "acc_teacher_2": "10",
        "acc_student_1": "20",
        "acc_student_2": "20",
        "acc_lab_1": "30",
        "acc_mgmt_1": "50",
        "acc_guest_1": "60",
        "acc_guest_2": "60",
    }
    lines = [config_header(name.replace("-", "_"))]
    lines.append("vlan batch 10 20 30 40 50 60\n#\n")
    # Some eNSP builds expose generated link indices as the next displayed GE port.
    # Configure the intended port and its common shifted neighbor to keep projects portable.
    if role.startswith("core_sw"):
        for port in range(1, 11):
            lines.append(
                f"interface GigabitEthernet0/0/{port}\n"
                " port link-type trunk\n"
                f" port trunk allow-pass vlan {trunks_all}\n"
                "#\n"
            )
    elif role.startswith("dist_"):
        for port in range(1, 14):
            lines.append(
                f"interface GigabitEthernet0/0/{port}\n"
                " port link-type trunk\n"
                f" port trunk allow-pass vlan {trunks_all}\n"
                "#\n"
            )
    elif role in {"server_sw", "mgmt_sw"}:
        for port in range(1, 4):
            lines.append(
                f"interface GigabitEthernet0/0/{port}\n"
                " port link-type trunk\n"
                f" port trunk allow-pass vlan {trunks_all}\n"
                "#\n"
            )
        access_vlan = role_vlan[role]
        for port in range(10, 14):
            lines.append(
                f"interface GigabitEthernet0/0/{port}\n"
                " port link-type access\n"
                f" port default vlan {access_vlan}\n"
                " stp edged-port enable\n"
                "#\n"
            )
    elif role.startswith("acc_"):
        for port in range(1, 4):
            lines.append(
                f"interface GigabitEthernet0/0/{port}\n"
                " port link-type trunk\n"
                f" port trunk allow-pass vlan {trunks_all}\n"
                "#\n"
            )
        access_vlan = role_vlan[role]
        for port in range(10, 14):
            lines.append(
                f"interface GigabitEthernet0/0/{port}\n"
                " port link-type access\n"
                f" port default vlan {access_vlan}\n"
                " stp edged-port enable\n"
                "#\n"
            )
    lines.append("user-interface con 0\nuser-interface vty 0 4\n#\nreturn\n")
    return "".join(lines)


def config_for_device(name: str, role: str) -> str | None:
    if name.startswith("AR-"):
        return router_config(name)
    if name.startswith("LSW-"):
        return switch_config(name, role)
    return None


def build_config_set() -> dict[str, Any]:
    configs = []
    for device in DEVICES:
        cfg = config_for_device(device.name, device.role)
        if cfg:
            configs.append({"deviceName": device.name, "deviceId": device_id(device.name), "commands": cfg})
    return {"configs": configs, "total": len(configs)}


def write_vrp_config(dev_dir: Path, cfg: str) -> None:
    dev_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dev_dir / "vrpcfg.zip", "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("vrpcfg.cfg", cfg.encode("gbk", errors="ignore"))
    (dev_dir / "vrpcfg.cfg").write_text(cfg, encoding="utf-8", newline="\n")


def build_topo_xml() -> str:
    positions = {device.name: (device.x, device.y) for device in DEVICES}
    ids = {device.name: device_id(device.name) for device in DEVICES}
    lines: list[str] = ['<?xml version="1.0" encoding="UNICODE" ?>', "<topo>", "    <devices>"]
    com_port = 2000
    for device in DEVICES:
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
    pair_seen: dict[tuple[str, str], int] = {}
    for link in LINKS:
        key = tuple(sorted((link.src, link.dst)))
        pair_seen[key] = pair_seen.get(key, 0) + 1
        parallel = 0 if pair_seen[key] == 1 else 14
        sx, sy = anchor(positions[link.src], positions[link.dst], parallel)
        tx, ty = anchor(positions[link.dst], positions[link.src], parallel)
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
        (1, 1, 15192286, 40, 25, 1180, 150),
        (1, 1, 15591143, 500, 300, 820, 310),
        (1, 1, 15254694, 40, 320, 420, 450),
        (1, 1, 15254694, 1350, 420, 360, 380),
        (1, 1, 9164245, 160, 690, 1480, 140),
        (1, 1, 11983542, 120, 890, 1540, 330),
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
        (770, 35, "WAN / Internet: ISP + outside test host"),
        (745, 250, "Edge: OSPF default route + NAT/PAT"),
        (560, 310, "Core routing: Inter-VLAN gateways, DHCP pools, ACLs"),
        (70, 335, "Server VLAN40: DNS .10 / WEB .20 / FTP .30"),
        (1365, 435, "Management VLAN50 + monitor host"),
        (530, 695, "Distribution: Teacher / Student / Lab / Guest"),
        (520, 890, "Access: VLAN10,20,30,50,60 clients"),
        (60, 1225, "Network checks: 6 VLANs, Access/Trunk, Inter-VLAN, OSPF, DHCP, DNS/Web/FTP, NAT/PAT, 2 ACLs"),
    ]
    for left, top, content in tips:
        right = left + max(100, min(760, 8 * len(content)))
        bottom = top + 20
        lines.append(
            f'        <txttip left="{left}" top="{top}" right="{right}" bottom="{bottom}" '
            f'content="{xml_attr(content)}" fontname="Consolas" fontstyle="0" editsize="100" '
            'txtcolor="-16777216" txtbkcolor="-7278960" charset="1" />'
        )
    lines.append("    </txttips>")
    lines.append("</topo>")
    return "\n".join(lines) + "\n"


def verification_plan() -> dict[str, Any]:
    return {
        "deviceChecks": {
            "AR-CORE-A": [
                "display ip interface brief",
                "display ospf peer",
                "display ip routing-table",
                "display acl 3000",
                "display current-configuration | include dhcp",
            ],
            "AR-CORE-B": [
                "display ip interface brief",
                "display ospf peer",
                "display ip routing-table",
                "display acl 3001",
            ],
            "AR-EDGE": [
                "display ip routing-table",
                "display nat session all",
                "display ospf peer",
            ],
            "LSW-CORE1": ["display vlan", "display port vlan", "display stp brief"],
            "LSW-CORE2": ["display vlan", "display port vlan", "display stp brief"],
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
            "symptom": "PC-STUDENT1 cannot access PC-ADMIN or management segment.",
            "steps": [
                "Check PC address and gateway.",
                "display port vlan on access switch.",
                "display ip interface brief on AR-CORE-A.",
                "display acl 3000 and confirm deny hit count.",
            ],
            "rootCause": "ACL 3000 intentionally blocks 192.168.20.0/24 to 192.168.50.0/24.",
            "repairDemo": "Add a higher-priority permit for one student host or remove traffic-filter inbound acl 3000 temporarily.",
        },
    }


def write_docs(out_dir: Path) -> None:
    (out_dir / "service_manual_steps.md").write_text(
        """# eNSP Server 服务手动步骤

如果 eNSP 的 Server 服务没有随工程自动恢复，按下面手动设置：

1. `SRV-DNS`：IP `192.168.40.10/24`，网关 `192.168.40.1`，开启 DNS，添加：
   - `www.campus.local -> 192.168.40.20`
   - `ftp.campus.local -> 192.168.40.30`
2. `SRV-WEB`：IP `192.168.40.20/24`，网关 `192.168.40.1`，DNS `192.168.40.10`，开启 HTTP。
3. `SRV-FTP`：IP `192.168.40.30/24`，网关 `192.168.40.1`，DNS `192.168.40.10`，开启 FTP，添加用户 `ftpuser / cisco`。

拓扑和网络侧配置已经把三台服务器放在 VLAN40。
""",
        encoding="utf-8",
    )
    (out_dir / "test_plan.md").write_text(render_test_plan_markdown(), encoding="utf-8")
    (out_dir / "topology_plan.json").write_text(__import__("json").dumps(build_plan(), ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "verification_plan.json").write_text(__import__("json").dumps(verification_plan(), ensure_ascii=False, indent=2), encoding="utf-8")

def render_test_plan_markdown() -> str:
    return """# eNSP 校园网络验收计划

## 连通性
- PC-TEACH1 获取 DHCP 地址后 ping `192.168.40.10`。
- PC-STUDENT1 获取 DHCP 地址后 ping `192.168.40.20`。
- PC-GUEST1 ping `198.51.100.10`，用于验证 NAT/PAT 外网访问。

## 服务
- DNS：`www.campus.local` 解析到 `192.168.40.20`。
- Web：从教师区或学生区打开 `http://www.campus.local`。
- FTP：使用 `ftpuser / cisco` 登录 `ftp.campus.local`。

## ACL
- ACL 3000：学生区 `192.168.20.0/24` 禁止访问管理区 `192.168.50.0/24`，允许访问服务器区。
- ACL 3001：访客区 `192.168.60.0/24` 禁止访问校园内网 `192.168.0.0/16`，允许访问外网。

## NAT/PAT
- 内网主机访问 `198.51.100.10`。
- 在 AR-EDGE 执行 `display nat session all`。

## 调试案例
- 现象：学生区不能访问管理区。
- 排查：地址 -> VLAN -> Trunk -> 路由表 -> ACL 命中。
- 根因：ACL 3000 按设计拒绝学生区到管理区的访问。
- 修复演示：临时删除过滤策略，或增加更高优先级的 permit 规则。
"""

def generate_project(
    output_dir: str | Path,
    project_name: str = "Campus_eNSP_MCP",
    overwrite: bool = True,
) -> dict[str, Any]:
    out_dir = Path(output_dir).expanduser().resolve()
    if out_dir.exists() and overwrite:
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    topo_name = f"{project_name}.topo" if not project_name.lower().endswith(".topo") else project_name
    topo_path = out_dir / topo_name
    topo_path.write_text(build_topo_xml(), encoding="utf-8", newline="\n")

    configs_dir = out_dir / "configs"
    configs_dir.mkdir(exist_ok=True)
    for item in build_config_set()["configs"]:
        cfg = str(item["commands"])
        device_name = str(item["deviceName"])
        dev_id = str(item["deviceId"])
        write_vrp_config(out_dir / dev_id, cfg)
        (configs_dir / f"{device_name}.cfg").write_text(cfg, encoding="utf-8", newline="\n")

    write_docs(out_dir)
    return {
        "success": True,
        "outputDir": str(out_dir),
        "topoPath": str(topo_path),
        "configsDir": str(configs_dir),
        "deviceCount": len(DEVICES),
        "linkCount": len(LINKS),
        "vlanCount": len(VLANS),
        "configDeviceCount": build_config_set()["total"],
        "manualServiceSteps": str(out_dir / "service_manual_steps.md"),
        "testPlan": str(out_dir / "test_plan.md"),
    }
