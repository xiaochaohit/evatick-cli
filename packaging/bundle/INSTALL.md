# EVA CLI 离线包安装

安装包内包含 EVA CLI 的 Python wheel、校验文件和跨平台安装脚本。

## 环境要求

- 64 位 CPython 3.11–3.14
- 安装轻量运行依赖时可以访问 Python 包索引

## macOS 或 Linux

```shell
sh install.sh
eva version
eva --help
```

默认安装到 `~/.local/share/eva`，并在 `~/.local/bin/eva` 创建命令链接。

可用环境变量：

- `EVA_INSTALL_ROOT`：隔离安装目录
- `EVA_BIN_DIR`：命令链接目录
- `EVA_PYTHON`：Python 可执行程序

## Windows PowerShell

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\install.ps1
eva version
```

默认安装到 `%LOCALAPPDATA%\eva`，命令入口为 `%LOCALAPPDATA%\eva\bin\eva.cmd`。

自定义安装目录：

```powershell
.\install.ps1 -InstallRoot D:\Apps\eva -BinDir D:\Apps\bin
```

## 完整性校验

`SHA256SUMS` 记录安装包内所有文件的 SHA-256。通过不可信渠道传输后，应在安装前校验。
