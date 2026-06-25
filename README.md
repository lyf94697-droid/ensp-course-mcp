# eNSP Course MCP

一个面向计算机网络课程设计的 eNSP MCP 服务。

它能帮 agent 生成校园网络拓扑、输出华为 VRP 配置、批量下发配置，并给出验收命令和调试案例。定位很明确：**做课设、毕设原型、实验演示时，把重复搭拓扑和重复写配置这部分省下来。**

> 这不是华为官方工具，也不是 eNSP 官方插件。它是一个基于 `.topo` 工程生成 + Telnet/Console CLI 自动化的开源 MCP 项目。

## 能做什么

内置一套中小型校园网络课程设计方案：

- 6 个 VLAN：教师区、学生区、实验室、服务器区、管理区、访客区
- 34 台左右设备，40+ 条链路，包含核心、汇聚、接入、服务器、外网区域
- Access / Trunk 配置
- 跨 VLAN 通信
- OSPF area 0 + 默认路由
- DHCP 地址池
- DNS / Web / FTP 服务规划
- NAT / PAT
- ACL 访问控制：
  - 学生区禁止访问管理区
  - 访客区禁止访问校园内网，但允许访问外网
- 验收命令、连通性测试、NAT 测试、ACL 测试、完整调试案例

## 重要限制

eNSP 和 Packet Tracer 不一样，没有稳定公开的 `addDevice/addLink` 画布控制接口。所以本项目采用更稳的路线：

1. 生成 `.topo` 拓扑工程。
2. 在 eNSP 里打开拓扑并启动设备。
3. MCP 扫描 eNSP 暴露的 Telnet/Console 端口。
4. MCP 批量下发 VRP 配置并保存。

有些 eNSP 版本不会稳定加载生成工程里的 `vrpcfg.zip`。如果打开设备还是 `<Huawei>`，不是项目失效，直接使用批量下发配置工具即可。

PC / Server 的 IP 和 DNS/Web/FTP 图形服务也不一定能由 `.topo` 稳定恢复，报告验收前建议手动确认。

## 快速安装

```powershell
git clone https://github.com/<your-name>/ensp-course-mcp.git
cd ensp-course-mcp
pip install -e . --no-deps --no-build-isolation
```

如果你本机已经能正常安装 MCP 依赖，也可以直接：

```powershell
pip install -e .
```

## MCP 客户端配置

通用 MCP JSON 配置示例：

```json
{
  "mcpServers": {
    "ensp-course-mcp": {
      "command": "ensp-course-mcp",
      "args": []
    }
  }
}
```

Codex 风格 TOML 配置示例：

```toml
[mcp_servers.ensp-course-mcp]
command = "ensp-course-mcp"
args = []
```

配置好后重启你的 agent / MCP 客户端。

## 工具列表

| 工具 | 用途 |
| --- | --- |
| `ensp_getCampusPlan` | 查看内置校园网方案 |
| `ensp_generateCampusProject` | 生成 `.topo`、配置、服务步骤、测试计划 |
| `ensp_generateCampusConfigs` | 输出所有 VRP 配置 |
| `ensp_getVerificationPlan` | 输出验收命令、业务测试、调试案例 |
| `ensp_scanTelnetPorts` | 扫描 eNSP 设备 Telnet/Console 端口 |
| `ensp_telnetConnect` | 连接单台 eNSP 设备 |
| `ensp_telnetExecute` | 在单台设备执行命令 |
| `ensp_telnetApplyConfig` | 给单台设备批量下发配置 |
| `ensp_applyCampusConfigsByPortRange` | 按默认端口映射一键下发整套校园网配置 |
| `ensp_saveCampusConfigsByPortRange` | 按默认端口映射一键保存整套校园网配置 |
| `ensp_telnetListSessions` | 查看当前 Telnet 会话 |
| `ensp_telnetDisconnect` | 断开 Telnet 会话 |

## 推荐使用流程

1. 调用 `ensp_generateCampusProject` 生成工程。
2. 在 eNSP 中打开生成的 `.topo`。
3. 启动设备，建议分批启动：先路由器，再核心/汇聚交换机，再接入交换机，最后 PC/Server。
4. 调用 `ensp_scanTelnetPorts`，确认端口在线。
5. 调用 `ensp_applyCampusConfigsByPortRange` 批量下发配置。
6. 调用 `ensp_saveCampusConfigsByPortRange` 保存设备配置。
7. 调用 `ensp_getVerificationPlan`，按命令截图验收。

默认端口映射从 2000 开始：

```text
AR-ISP          2000
AR-EDGE         2001
AR-CORE-A       2002
AR-CORE-B       2003
LSW-CORE1       2004
...
LSW-IOT-ACC     2019
```

## 服务器手动服务项

如果 eNSP Server 图形服务没有自动恢复，请手动设置：

```text
SRV-DNS
IP: 192.168.40.10/24
Gateway: 192.168.40.1
DNS: On
www.campus.local -> 192.168.40.20
ftp.campus.local -> 192.168.40.30

SRV-WEB
IP: 192.168.40.20/24
Gateway: 192.168.40.1
HTTP: On

SRV-FTP
IP: 192.168.40.30/24
Gateway: 192.168.40.1
FTP: On
User: ftpuser / cisco
```

## 适合谁

- 计算机网络课程设计
- 网络工程实验演示
- eNSP 拓扑和 VRP 配置自动化
- 想让 agent 帮忙生成、配置、验收网络实验的人

## 不适合什么

- 不适合控制真实生产网络
- 不保证兼容所有 eNSP / VirtualBox / Windows 版本
- 不提供华为官方支持
- 不绕过 eNSP 本身限制

## 开发

```powershell
python -m py_compile (Get-ChildItem -Path .\src\ensp_course_mcp -Filter *.py | ForEach-Object { $_.FullName })
python -c "from ensp_course_mcp.tools import TOOLS; print(len(TOOLS)); print([t['name'] for t in TOOLS])"
```

## 许可证

MIT License. See [LICENSE](LICENSE).
