# OpenClaw + Hermes 一键安装包

安装即用，内置引导模型。Hermes启动后自动引导你配置自己的模型，配完后引导模型自动清除。

## 快速开始

### 1. 安装

右键 `install.bat` → 以管理员身份运行

自动完成：
- 安装 Node.js（如未安装）
- 安装 OpenClaw
- 安装 Hermes（WSL环境）
- 写入引导配置（内置讯飞模型）
- 启动 Gateway + Hermes

### 2. Hermes引导配置

安装完成后Hermes自动启动，会引导你：
- 选择模型提供商（DeepSeek/OpenAI/Moonshot/Qwen/自定义）
- 输入API Key
- 确认后自动清除引导模型配置

### 3. 重启生效

配置完成后重启Gateway：
```
Ctrl+C → openclaw gateway
```

## 手动配置（如果Hermes引导失败）

运行：
```
python setup_core.py cleanup-oc deepseek sk-xxx https://api.deepseek.com deepseek-chat
python setup_core.py cleanup-hermes deepseek sk-xxx https://api.deepseek.com deepseek-chat
```

查看状态：
```
python setup_core.py status
```

## 文件说明

| 文件 | 用途 |
|------|------|
| `install.bat` | 一键安装脚本 |
| `bootstrap_openclaw.json` | OpenClaw引导配置模板 |
| `bootstrap_hermes.yaml` | Hermes引导配置模板 |
| `setup_core.py` | 配置管理核心（写入/清除/状态） |

## 引导模型说明

安装后默认使用讯飞 astron-code-latest，让你立刻能体验。

Hermes引导你配好自己的模型后，引导模型的API Key和配置会从：
- `~/.openclaw/openclaw.json`（OpenClaw配置）
- `~/.hermes/config.yaml`（Hermes配置）
- `~/.hermes/.env`（Hermes环境变量）

全部自动清除，不留痕迹。

## 系统要求

- Windows 10/11
- 管理员权限
- Python 3.x（配置管理用）
- WSL（Hermes运行环境）

## 控制台

http://localhost:18789