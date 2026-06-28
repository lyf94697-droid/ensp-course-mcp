from ensp_automation_mcp.campus import build_config_set, build_plan, verification_plan
from ensp_automation_mcp.standard import (
    build_standard_config_set,
    build_standard_plan,
    generate_standard_project,
    standard_verification_plan,
)


def test_builtin_plan_shape() -> None:
    plan = build_plan()
    assert plan["summary"]["deviceCount"] == 34
    assert plan["summary"]["linkCount"] == 41
    assert plan["summary"]["vlanCount"] == 6
    assert len(plan["vlans"]) == 6


def test_config_set_contains_expected_vrp_devices() -> None:
    config_set = build_config_set()
    device_names = {item["deviceName"] for item in config_set["configs"]}
    assert config_set["total"] == 20
    assert {"AR-EDGE", "AR-CORE-A", "AR-CORE-B", "LSW-CORE1"} <= device_names


def test_campus_server_nodes_prefill_valid_network_settings() -> None:
    plan = build_plan()
    server_devices = {item["name"]: item for item in plan["devices"] if item["model"] == "Server"}
    assert {"SRV-DNS", "SRV-WEB", "SRV-FTP", "SRV-MON"} <= set(server_devices)
    assert "-ipaddr 192.168.40.10" in server_devices["SRV-DNS"]["settings"]
    assert "-gateway 192.168.40.1" in server_devices["SRV-DNS"]["settings"]
    assert "_www.campus.local_192.168.40.20" in server_devices["SRV-DNS"]["settings"]
    assert "-ipaddr 192.168.40.20" in server_devices["SRV-WEB"]["settings"]
    assert "-gateway 192.168.40.1" in server_devices["SRV-WEB"]["settings"]
    assert "-ipaddr 192.168.40.30" in server_devices["SRV-FTP"]["settings"]
    assert "-gateway 192.168.40.1" in server_devices["SRV-FTP"]["settings"]
    assert "-ipaddr -ipaddr" not in " ".join(item["settings"] for item in server_devices.values())


def test_campus_switch_config_covers_shifted_ensp_ports() -> None:
    config_set = build_config_set()
    server_sw = next(item for item in config_set["configs"] if item["deviceName"] == "LSW-SERVER")
    core_sw = next(item for item in config_set["configs"] if item["deviceName"] == "LSW-CORE1")
    assert "interface GigabitEthernet0/0/3\n port link-type trunk" in server_sw["commands"]
    assert "interface GigabitEthernet0/0/13\n port link-type access\n port default vlan 40" in server_sw["commands"]
    assert "interface GigabitEthernet0/0/10\n port link-type trunk" in core_sw["commands"]


def test_edge_config_uses_supported_second_core_link() -> None:
    config_set = build_config_set()
    edge = next(item for item in config_set["configs"] if item["deviceName"] == "AR-EDGE")
    commands = edge["commands"]
    assert "interface Ethernet0/0/0" in commands
    assert "interface Vlanif100" in commands
    assert "ip address 10.0.0.5 255.255.255.252" in commands


def test_campus_guest_acl_allows_own_gateway_before_campus_deny() -> None:
    config_set = build_config_set()
    core_b = next(item for item in config_set["configs"] if item["deviceName"] == "AR-CORE-B")
    commands = core_b["commands"]
    permit = "rule 1 permit ip source 192.168.60.0 0.0.0.255 destination 192.168.60.1 0.0.0.0"
    deny = "rule 5 deny ip source 192.168.60.0 0.0.0.255 destination 192.168.0.0 0.0.255.255"
    assert permit in commands
    assert commands.index(permit) < commands.index(deny)


def test_verification_plan_has_network_lab_evidence() -> None:
    plan = verification_plan()
    assert "AR-EDGE" in plan["deviceChecks"]
    assert "display nat session all" in plan["deviceChecks"]["AR-EDGE"]
    assert len(plan["pingTests"]) >= 5
    assert plan["debugCase"]["rootCause"]


def test_standard_plan_shape() -> None:
    plan = build_standard_plan()
    assert plan["summary"]["deviceCount"] == 13
    assert plan["summary"]["linkCount"] == 12
    assert plan["summary"]["vlanCount"] == 6
    assert len(plan["vlans"]) == 6


def test_standard_config_set_contains_expected_devices() -> None:
    config_set = build_standard_config_set()
    device_names = {item["deviceName"] for item in config_set["configs"]}
    assert config_set["total"] == 4
    assert {"AR-ISP", "AR-EDGE", "LSW-CORE", "LSW-ACCESS"} == device_names


def test_standard_edge_config_has_core_features() -> None:
    config_set = build_standard_config_set()
    edge = next(item for item in config_set["configs"] if item["deviceName"] == "AR-EDGE")
    commands = edge["commands"]
    assert "nat outbound 2000" in commands
    assert "interface GigabitEthernet0/0/1.10" in commands
    assert "interface GigabitEthernet0/0/1.60" in commands
    assert "acl number 3000" in commands
    assert "acl number 3001" in commands
    assert "rule 1 permit ip source 192.168.60.0 0.0.0.255 destination 192.168.60.1 0.0.0.0" in commands


def test_standard_verification_plan_has_evidence() -> None:
    plan = standard_verification_plan()
    assert "AR-EDGE" in plan["deviceChecks"]
    assert "display nat session all" in plan["deviceChecks"]["AR-EDGE"]
    assert len(plan["pingTests"]) >= 5
    assert plan["debugCase"]["rootCause"]


def test_generate_standard_project(tmp_path) -> None:
    result = generate_standard_project(tmp_path / "standard", "Standard_Test", True)
    assert result["success"] is True
    assert result["deviceCount"] == 13
    assert result["linkCount"] == 12
    assert result["configDeviceCount"] == 4
    assert (tmp_path / "standard" / "Standard_Test.topo").exists()
    assert (tmp_path / "standard" / "configs" / "AR-EDGE.cfg").exists()
    topo = (tmp_path / "standard" / "Standard_Test.topo").read_text(encoding="utf-8")
    assert 'name="SRV-DNS"' in topo
    assert "-ipaddr 192.168.40.10" in topo
    assert "system_mac=" in topo
