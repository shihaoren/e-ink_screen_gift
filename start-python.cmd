@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0backend" || exit /b 1

echo Python 接口  http://127.0.0.1:8000/api/v1/health
if exist "dist\wifi\index.html" echo 网站首页     http://127.0.0.1:8000/

rem Only reuse a healthy server exposing this project's Wi-Fi API.
powershell.exe -NoProfile -NonInteractive -Command "try { $url='http://127.0.0.1:8000'; $health=Invoke-RestMethod ($url+'/api/v1/health') -TimeoutSec 2; if ($health.status -eq 'ok' -and (Invoke-RestMethod ($url+'/openapi.json') -TimeoutSec 2).paths.'/api/wifi/status') { exit 0 } } catch {}; exit 1"
if not errorlevel 1 (
    echo Python 服务已在运行。修改后端代码或 .env 后，请重启原服务。
    popd
    pause
    exit /b 0
)

where.exe uv.exe >nul 2>&1
if errorlevel 1 (
    echo 找不到 uv。请先安装 uv 并重新打开终端。
    goto failed
)
if not exist ".env" (
    echo 正在生成本机测试配置，不会打印配网码。
    uv run --locked python -c "from secrets import token_urlsafe; open('.env','x',encoding='utf-8').write('INK_WIFI_WEB_TOKEN='+token_urlsafe(32)+'\nINK_WIFI_DEVICE_TOKEN='+token_urlsafe(32)+'\nINK_WIFI_HOTSPOT_SSID=DuduSetup\nINK_JUHE_WEATHER_KEY=\nINK_JUHE_CALENDAR_KEY=\n')"
    if errorlevel 1 goto failed
)
echo 按 Ctrl+C 停止本窗口启动的服务。
if not exist "calendar.local.yml" copy /-Y "calendar.example.yml" "calendar.local.yml" >nul
set "INK_LOCAL_MEDIA=1"
uv run --locked --env-file .env uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
if errorlevel 1 goto failed
popd
exit /b 0

:failed
popd
echo Python 启动失败，请检查上面的提示。
pause
exit /b 1
