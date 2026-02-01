@echo off
chcp 65001 >nul
title giffgaff 自动化脚本

echo.
echo ========================================
echo    giffgaff SIM 卡自动订单脚本
echo ========================================
echo.

:menu
echo 请选择操作:
echo 1. 安装依赖和设置环境
echo 2. 测试配置文件
echo 3. 运行自动化脚本
echo 4. 退出
echo.
set /p choice=请输入选项 (1-4): 

if "%choice%"=="1" goto install
if "%choice%"=="2" goto test
if "%choice%"=="3" goto run
if "%choice%"=="4" goto exit
echo 无效选项，请重新选择
goto menu

:install
echo.
echo 🔄 开始安装...
python install.py
if %errorlevel% neq 0 (
    echo.
    echo ❌ 安装失败，请检查错误信息
    pause
    goto menu
)
echo.
echo ✅ 安装完成！
pause
goto menu

:test
echo.
echo 🧪 测试配置文件...
python test_config.py
if %errorlevel% neq 0 (
    echo.
    echo ❌ 配置测试失败，请修改 config.py 文件
    pause
    goto menu
)
echo.
echo ✅ 配置测试通过！
pause
goto menu

:run
echo.
echo 🚀 运行自动化脚本...
echo ⚠️ 请确保已经正确配置 config.py 文件！
echo.
pause
python giffgaff_automation.py
echo.
echo 脚本执行完成
pause
goto menu

:exit
echo.
echo 👋 再见！
timeout /t 2 >nul
exit
