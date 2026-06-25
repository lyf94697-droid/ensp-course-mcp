# 贡献说明

欢迎提交 issue、改进文档、补充 eNSP 版本兼容经验，或者增加新的网络实验模板。

## 开发步骤

```powershell
git clone https://github.com/<your-name>/ensp-automation-mcp.git
cd ensp-automation-mcp
pip install -e . --no-deps --no-build-isolation
```

本地检查：

```powershell
python -m py_compile (Get-ChildItem -Path .\src\ensp_automation_mcp -Filter *.py | ForEach-Object { $_.FullName })
python -c "from ensp_automation_mcp.tools import TOOLS; print([t['name'] for t in TOOLS])"
```

## 提交建议

- 新增工具时同步更新 `src/ensp_automation_mcp/tools.py`、`README.md` 和相关文档。
- 生成的 `.topo`、配置输出、缓存文件不要提交。
- 涉及 eNSP 兼容性的改动，请说明 eNSP、VirtualBox、Windows 版本。
- 不要提交真实学校、公司或生产网络的地址、设备名、账号密码。

## 安全边界

这个项目面向教学仿真，不用于真实生产网络自动化。提交案例时请使用匿名化名称和私有地址段。
