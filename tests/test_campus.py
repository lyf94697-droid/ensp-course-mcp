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


def test_edge_config_uses_supported_second_core_link() -> None:
    config_set = build_config_set()
    edge = next(item for item in config_set["configs"] if item["deviceName"] == "AR-EDGE")
    commands = edge["commands"]
    assert "interface Ethernet0/0/0" in commands
    assert "interface Vlanif100" in commands
    assert "ip address 10.0.0.5 255.255.255.252" in commands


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
