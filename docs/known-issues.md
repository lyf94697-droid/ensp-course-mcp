# 已知问题

## 打开拓扑后设备还是 `<Huawei>`

这是 eNSP 常见兼容问题。有些版本不会稳定加载生成目录里的 `vrpcfg.zip`。

处理方式：

1. 启动设备。
2. 调用 `ensp_scanTelnetPorts`。
3. 调用 `ensp_applyCampusConfigsByPortRange`。
4. 调用 `ensp_saveCampusConfigsByPortRange`。

## 启动全部卡在某个百分比

复杂拓扑里同时启动太多 AR、LSW、PC、Server 时，eNSP / VirtualBox 可能卡住进度条。

建议分批启动：

1. 先启动路由器。
2. 再启动核心交换机。
3. 再启动汇聚、接入交换机。
4. 最后启动 PC / Server。

如果端口已经能扫描到，说明 VRP 设备可能已经可以配置，不一定要等进度条完全结束。

## PC / Server 的 IP 没有恢复

PC / Server 图形终端的 IP 和服务开关不如 VRP 配置稳定。验收前请手动确认：

- PC 是否 DHCP 获取地址
- Server 是否配置静态 IP
- DNS / HTTP / FTP 是否开启

## Telnet 端口扫不到

检查：

- eNSP 设备是否已经启动
- 端口范围是否正确
- 防火墙是否拦截本机回环连接
- eNSP 是否以管理员权限运行

默认端口通常从 2000 开始，但不同工程可能不同。
