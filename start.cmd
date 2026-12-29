@echo off
setlocal
chcp 65001 >nul
echo [1/2] 构建 Vue 配网页
call "%~dp0start-vue.cmd" build
if errorlevel 1 exit /b 1
echo [2/2] 启动 Python 服务
call "%~dp0start-python.cmd"
exit /b %errorlevel%
