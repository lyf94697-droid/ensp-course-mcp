---
name: ensp-course-mcp
description: Use when the user wants to generate Huawei eNSP campus-network course-design topologies, VRP configs, Telnet automation, or verification plans.
---

# eNSP Course MCP Skill

使用这个 skill 时，优先通过 MCP 工具完成：

1. `ensp_getCampusPlan`：查看内置校园网课程设计方案。
2. `ensp_generateCampusProject`：生成 `.topo`、VRP 配置、服务手动步骤、测试计划。
3. eNSP 打开 `.topo` 并启动设备后，使用：
   - `ensp_scanTelnetPorts`
   - `ensp_applyCampusConfigsByPortRange`
   - `ensp_saveCampusConfigsByPortRange`
4. 验收时调用 `ensp_getVerificationPlan`，再跑 `display`、`ping`、`display acl`、`display nat session all` 等命令。

注意：

- 这是原创教学自动化 MCP，不是华为官方插件。
- eNSP 没有 Packet Tracer 那种稳定公开的画布控制接口，所以本项目采用 `.topo` 生成 + CLI 自动化路线。
- 如果设备打开后还是 `<Huawei>`，说明 eNSP 没有稳定加载配置文件，直接批量下发配置即可。
- Server 的 DNS/Web/FTP 图形服务如果不能从工程自动恢复，需要告诉用户手动开启。
