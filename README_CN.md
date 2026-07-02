# DST 服务器管理器 v0.3.1 修正版

修复了首次配置完成后无法进入主界面的问题，并增加启动错误日志。

建议先双击 `run_debug.bat` 测试。

# DST 服务器管理器 v0.3 通用版

本版本先完成“真正的软件基础”，暂时不继续处理 Mod 下载问题。

## 主要功能

- 首次运行配置向导
- 自动检测常见 DST Dedicated Server 目录
- 自动检测 Klei 世界目录
- 自动列出 Cluster
- 不写死用户名、盘符或世界名称
- Master / Caves 状态监控
- 启动、停止、重启服务器
- 实时查看 Master / Caves 日志
- 最近错误摘要
- 创建 ZIP 世界备份
- 在软件中重新配置路径
- 可构建 Windows EXE

## 开发模式运行

双击：

```text
run_dev.bat
```

## 构建 EXE

双击：

```text
build_exe.bat
```

完成后程序位于：

```text
dist\DSTServerManager\DSTServerManager.exe
```

## 配置保存位置

配置保存在：

```text
%APPDATA%\DSTServerManager\config.json
```

因此不会把任何人的用户名和服务器路径写死在软件源码中。

## 当前范围

v0.3 先完成通用软件框架与核心服务器管理。

Mod 下载、Mod 诊断和 Mod 冲突分析将在后续版本单独处理。
