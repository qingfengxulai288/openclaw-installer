@echo off
chcp 65001 >nul
title OpenClaw + Hermes 一键安装

echo.
echo ══════════════════════════════════════════════════
echo   OpenClaw + Hermes 一键安装
echo   安装后Hermes引导你配置自己的模型
echo ══════════════════════════════════════════════════
echo.

:: 检查管理员权限
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] 需要管理员权限，正在请求提权...
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

:: Step 1: 检查并安装 Node.js
echo [1/6] 检查 Node.js...
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] 未检测到 Node.js，正在安装...
    powershell -Command "winget install OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements"
    call :refresh_path
)
for /f "tokens=*" %%v in ('node --version 2^>nul') do echo [✓] Node.js %%v

:: Step 2: 安装 OpenClaw
echo.
echo [2/6] 安装 OpenClaw...
call npm install -g openclaw
echo [✓] OpenClaw 安装完成

:: Step 3: 写入OpenClaw引导配置
echo.
echo [3/6] 写入 OpenClaw 引导配置...
set "OC_DIR=%USERPROFILE%\.openclaw"
if not exist "%OC_DIR%" mkdir "%OC_DIR%"
if not exist "%OC_DIR%\openclaw.json" (
    python --version >nul 2>&1
    if %errorlevel% equ 0 (
        python "%~dp0setup_core.py" bootstrap-oc "%~dp0bootstrap_openclaw.json"
    ) else (
        powershell -Command "Copy-Item '%~dp0bootstrap_openclaw.json' '%USERPROFILE%\.openclaw\openclaw.json' -Force"
    )
)
echo [✓] OpenClaw 配置就绪

:: Step 4: 安装 Hermes (WSL)
echo.
echo [4/6] 安装 Hermes Agent...
wsl --list --quiet 2>nul | findstr /i "Ubuntu" >nul
if %errorlevel% neq 0 (
    echo [!] 正在安装 WSL + Ubuntu...
    wsl --install -d Ubuntu-24.04
    echo [!] 需要重启电脑完成WSL安装，重启后重新运行此脚本
    pause
    exit /b 0
)
wsl -d Ubuntu-24.04 -- bash -c "which hermes >/dev/null 2>&1 || pip install hermes-agent 2>/dev/null; echo done"
echo [✓] Hermes 安装完成

:: Step 5: 写入Hermes引导配置
echo.
echo [5/6] 写入 Hermes 引导配置...
wsl -d Ubuntu-24.04 -- bash -c "python3 /mnt/c/Users/1/openclaw/workspace/openclaw-installer/setup_core.py bootstrap-hermes /mnt/c/Users/1/openclaw/workspace/openclaw-installer/bootstrap_hermes.yaml"
echo [✓] Hermes 配置就绪

:: Step 6: 运行doctor + 启动
echo.
echo [6/6] 系统检查...
call openclaw doctor --fix

echo.
echo ══════════════════════════════════════════════════
echo   安装完成！
echo.
echo   正在启动 OpenClaw Gateway + Hermes...
echo   Hermes 会引导你配置自己的模型
echo   配置完成后引导模型自动清除
echo.
echo   控制台: http://localhost:18789
echo ══════════════════════════════════════════════════
echo.

start http://localhost:18789

:: 启动Gateway（后台）
start /b openclaw gateway

:: 等Gateway启动
timeout /t 5 /nobreak >nul

:: 启动Hermes引导
wsl -d Ubuntu-24.04 -- bash -c "hermes -z '你是OpenClaw安装引导助手。请引导用户配置自己的AI模型。步骤：1.问用户要用哪个provider(deepseek/openai/moonshot/qwen/custom) 2.要API Key 3.要Base URL和模型名 4.确认后调用setup_core.py cleanup配置 5.告诉用户重启Gateway生效。当前使用的是内置引导模型，配好后会自动清除。开始引导吧。'"

exit /b

:refresh_path
for /f "tokens=2*" %%a in ('reg query "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment" /v Path 2^>nul') do set "syspath=%%b"
for /f "tokens=2*" %%a in ('reg query "HKCU\Environment" /v Path 2^>nul') do set "usrpath=%%b"
set "PATH=%syspath%;%usrpath%"
goto :eof