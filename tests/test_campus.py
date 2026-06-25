from ensp_automation_mcp.campus import build_config_set, build_plan, verification_plan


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
