# Python 服务

FastAPI 同源提供 Vue 网站、健康检查和手机热点配网接口。浏览和本地预览无需配网。绘图与内容发布仍待接入。

## 本机启动

准备 Python 3.12 或更高版本及 uv。本轮验证使用 Python 3.13。SQLite 由 Python 标准库提供，不需要另装数据库服务、创建账号或导入 SQL。

Windows 下在本目录运行 `..\start-python.cmd` 即可启动接口。脚本会复用已运行的本机服务，缺少 `.env` 时创建随机测试配置，已有文件保持原样。希望同时构建并使用网页时，运行 `..\start.cmd`。详见[根目录启动步骤](../README.md#启动网站)。

已有本机配置时，也可以在 `backend/` 手动执行以下命令。

```powershell
uv run --locked --env-file .env uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

访问[网站首页](http://127.0.0.1:8000/)。`app/main.py` 的 `WEB_ROUTES` 只为已知网页路径返回 Vue 入口，`/wifi` 保留给二维码。新增页面时同步更新前后端路由。服务启动时挂载 `dist/wifi/assets/`。未构建时页面返回 503，API 仍可独立工作。首次构建或更新 Python 路由后需重启服务。仅测试健康检查可从仓库根目录执行以下命令。

```powershell
Set-Location backend
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000
```

启动后访问 [健康检查](http://127.0.0.1:8000/api/v1/health)。新库预期返回 `{"status":"ok","schema_version":0}`。健康检查只读，运行时数据库丢失将返回 503。按 Ctrl+C 停止本地服务。

## 启用配网

启动前用 uv 的 `--env-file .env` 显式加载本机配置，或在部署平台的私有环境中同时设置以下变量。三项留空时健康检查可用，配网接口返回 503。

| 环境变量 | 用途 |
| --- | --- |
| `INK_WIFI_WEB_TOKEN` | 在网页输入的配网码，提交和查状态使用的 Bearer 令牌，不含 `Bearer ` 前缀 |
| `INK_WIFI_DEVICE_TOKEN` | 设备取配置与上报使用的 Bearer 令牌，与固件私有配置一致 |
| `INK_WIFI_HOTSPOT_SSID` | 固件配置的临时引导热点名称，用于阻止提交同名家庭网络 |

两条令牌必须不同，各用 32–256 个字母、数字或 `._~-`。公网入口应使用 HTTPS，并让 Uvicorn 以单进程运行，例如 `uv run --locked uvicorn app.main:app --workers 1`。反向代理保留设备配置响应的 Content-Length 并关闭配置路径压缩。关闭包含请求体和授权头的访问日志。接口字段、权限和状态见[设备协议](../docs/device.md#配网-api)。

## 目录和数据

| 路径 | 责任 |
| --- | --- |
| `pyproject.toml`、`uv.lock` | 维护依赖及版本锁，换机重新同步，不复制虚拟环境 |
| `app/main.py`、`app/api.py` | 应用工厂、启动生命周期、HTTP 路由 |
| `app/config.py`、`app/database.py` | 数据目录、SQLite 初始化与只读检查 |
| `app/wifi_api.py`、`app/services/wifi.py` | 配网路由、候选配置缓存和 SQLite 状态 |
| `app/rendering/` | 预留绘图模块，当前仅有包声明 |
| `tests/` | 进程内测试初始化、静态页面与配网协议。`serve_wifi.py` 仅供 Vue 浏览器测试启动临时服务 |
| `data/screen.sqlite3` | 首次启动自动创建，仅存本机 |

可用环境变量 `INK_DATA_DIR` 指定独立数据目录，相对路径从 `backend/` 解析。配网启用后自动创建 `wifi_provisioning`，仅保留任务编号、状态、时限及原因。家庭 Wi-Fi 只在内存短暂存在。保留运行库及备份可延续配网编号。开发电脑上的本地库仍各自管理。

## 验证

在 `backend/` 下运行。测试不需要启动 Uvicorn 或连接 ESP32。

```powershell
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
```

Pillow 已锁定供后续使用，当前启动流程不加载旧绘图脚本。
