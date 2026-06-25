# 快速开始

## 1. 安装

```powershell
git clone https://github.com/<your-name>/ensp-automation-mcp.git
cd ensp-automation-mcp
pip install -e . --no-deps --no-build-isolation
```

## 2. 配置 MCP 客户端

通用 MCP JSON：

```json
{
  "mcpServers": {
    "ensp-automation-mcp": {
      "command": "ensp-automation-mcp",
      "args": []
    }
  }
}
```

Codex TOML：

```toml
[mcp_servers.ensp-automation-mcp]
command = "ensp-automation-mcp"
args = []
```

## 3. 生成拓扑

让 agent 调用：

```text
ensp_generateCampusProject
```

会得到：

- `.topo` 工程
- `configs/*.cfg`
- `service_manual_steps.md`
- `test_plan.md`
- `topology_plan.json`
- `verification_plan.json`

## 4. 打开 eNSP 并启动设备

建议分批启动：

1. AR-ISP、AR-EDGE、AR-CORE-A、AR-CORE-B
2. LSW-CORE1、LSW-CORE2
3. 汇聚和接入交换机
4. PC 和 Server

如果“启动全部”卡住，先不要急着关，等一会儿后用端口扫描确认 VRP 设备是否已经在线。

## 5. 批量下发配置

让 agent 调用：

```text
ensp_scanTelnetPorts
ensp_applyCampusConfigsByPortRange
ensp_saveCampusConfigsByPortRange
```

## 6. 验收

让 agent 调用：

```text
ensp_getVerificationPlan
```

然后按输出命令截图。
