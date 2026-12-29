@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0my-love-project" || exit /b 1
where.exe npm.cmd >nul 2>&1
if errorlevel 1 (
    echo 找不到 npm。请先安装 Node.js 并重新打开终端。
    goto failed
)
if not exist "node_modules\.bin\vite.cmd" (
    echo 正在按 package-lock.json 安装前端依赖，首次运行需要联网。
    call npm.cmd ci --ignore-scripts --no-audit --no-fund --replace-registry-host=always --registry=https://registry.npmjs.org/
    if errorlevel 1 goto failed
)
if /i "%~1"=="build" (
    call npm.cmd run build
) else (
    echo Vue 开发页  http://127.0.0.1:5173/wifi
    echo 接口由 8000 端口的 Python 服务提供。按 Ctrl+C 停止开发服务器。
    call npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
)
if errorlevel 1 goto failed
popd
exit /b 0

:failed
popd
echo Vue 启动或构建失败，请检查上面的提示。
pause
exit /b 1
