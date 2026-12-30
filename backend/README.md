# Python 服务

FastAPI 同源提供 Vue 网站、健康检查和手机热点配网接口。礼物七色预览无需配网，不会发布内容。

## 本机启动

准备 Python 3.12 或更高版本及 uv。本轮验证使用 Python 3.13。SQLite 由 Python 标准库提供，不需要另装数据库服务、创建账号或导入 SQL。

Windows 下在本目录运行 `..\start-python.cmd` 即可启动接口。脚本会复用已运行的本机服务，缺少 `.env` 时创建随机测试配置，已有文件保持原样。希望同时构建并使用网页时，运行 `..\start.cmd`。详见[根目录启动步骤](../README.md#启动网站)。

已有本机配置时，也可以在 `backend/` 手动执行以下命令。

```powershell
uv run --locked --env-file .env uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

本机启动脚本设置 `INK_LOCAL_MEDIA=1`。只有本机回环请求可通过 `/local-media/{slot}` 读取原 Vue 工程中固定的两张头像和一张照片。直接运行 uvicorn 默认不启用，缺图或未启用时前端回退到爱心。公网部署不要启用该开关。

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
| `app/services/calendar.py`、`calendar_config.py`、`juhe.py` | 合成当日快照、读取本机日期、访问聚合天气与节假日 |
| `app/rendering/` | 按面板配置生成照片或纯文字日历，返回同源七色 PNG、BIN 和 CRC32 |
| `tests/` | 进程内测试初始化、静态页面与配网协议。`serve_wifi.py` 仅供 Vue 浏览器测试启动临时服务 |
| `data/screen.sqlite3` | 首次启动自动创建，仅存本机 |

可用环境变量 `INK_DATA_DIR` 指定独立数据目录，相对路径从 `backend/` 解析。配网启用后自动创建 `wifi_provisioning`，仅保留任务编号、状态、时限及原因。家庭 Wi-Fi 只在内存短暂存在。保留运行库及备份可延续配网编号。开发电脑上的本地库仍各自管理。

## 天气和私人日期

只编辑本机 `backend/.env` 和 `backend/calendar.local.yml`。两个文件都已忽略。首次使用根目录 `start-python.cmd` 会创建缺失的配置，不会覆盖已有文件。换机需私下转移真实配置。已有的配网变量请保留。

1. 将 [.env.example](.env.example) 中两项补到本机 `.env`，已存在则直接填值。分别使用聚合天气和节假日两项服务的密钥，允许只配置其中一项。留空的接口不会发请求。

   ```dotenv
   INK_JUHE_WEATHER_KEY=
   INK_JUHE_CALENDAR_KEY=
   ```

2. 按 [calendar.example.yml](calendar.example.yml) 编辑本机 `calendar.local.yml`。填城市名或带引号的城市 ID，城市留空也会停用天气。没有提醒时写 `special_dates: []`。下列仅为虚构示例。

   ```yaml
   city: "苏州"
   special_dates:
     - {name: "生日快乐", type: birthday, date: "05-20"}
     - {name: "恋爱纪念日", type: anniversary, date: "06-18"}
     - {name: "特别的一天", type: custom, date: "2027-01-01"}
   ```

3. 已运行的后端需重启。也可在 `backend/` 执行下方命令单独生成当天样例，默认输出 `data/render-demo/today.png` 和 `today.bin`，再次执行会覆盖这两个样例。请使用本机安装的中文字体。命令不会发布或发给相框。

   ```powershell
   uv run --locked --env-file .env python -m app.render_today --font C:/Windows/Fonts/msyh.ttc
   ```

私人提醒使用公历，名称 1–8 个字符。`MM-DD` 每年重复，2 月 29 日仅闰年出现。`YYYY-MM-DD` 只显示一次，优先于重复日期，同级按列表顺序取首条。生日带蛋糕，纪念日带烟花。提醒优先于节日、节气、农历。YAML 配置错误时禁用本机提醒和城市，并在日志中提示检查字段。禁止把密钥放进 YAML。

FastAPI 启动时创建 `app.state.calendar`，按需调用 `.today()` 或 `.render_today(content, profile, assets)`。服务按北京时间取当天，天气缓存 30 分钟，节假日按日缓存，跨日重取。失败的接口等 60 秒再试。缓存只在当前进程有效，单独运行样例会重新查询已配置的接口。缺少天气信息时仍能生成公历和私人提醒。未开放单独的天气查询路由，礼物预览使用当日快照。

## 礼物七色预览

`POST /api/v1/preview` 接收 JSON，允许 `title`、`text`、`img` 三个可选字符串。至少提供一项有效内容。图片沿用网页 FileReader 的 JPG 或 PNG Base64 Data URL，解码后最多 5 MiB，禁止远程 URL。后端限制请求体大小和同时生成的预览数量，在工作线程调用 `CalendarService.render_today()`，按 5.65 F 的观看方向返回 `image/png`。不保存图文、版本或帧，不下发到设备，响应设置 `Cache-Control: no-store`。

- `INK_RENDER_FONT` 可指定后端中文字体，默认查找 Windows 微软雅黑、Linux Noto Sans CJK 或 macOS 苹方。字体或图标不可用、渲染繁忙返回 503，网页可重试。413、415、422 分别表示请求过大、格式不支持和草稿校验失败，返回字段名与可显示提示。
- 当前预览未鉴权，图片可能包含私人纪念日。仅适合可信环境。公网部署前限制访问并禁用请求体和响应体日志。当前启动脚本只绑定本机回环地址。
- 后端更新后需重启原服务。使用 `tests/test_preview.py` 验证 PNG 与直接绘图结果一致、草稿不落盘和无效输入处理。

## 离线生成日历

在 `backend/` 使用已同步的虚拟环境。下面的 PowerShell 示例将固定快照输出到本机忽略目录。不启动服务，不需要设备，也不需要联网取天气。字体路径请按本机安装情况设置，字体文件不入库。

```powershell
$env:PYTHONUTF8 = "1"
@'
from datetime import date
from pathlib import Path
from app.rendering import PANEL_565F, Assets, Content, Snapshot, render, verify_frame

assets = Assets(Path("C:/Windows/Fonts/msyh.ttc"))
content = Content(title="写给今天的你", text="愿你每天醒来\n都有新的期待")
snapshot = Snapshot(date(2024, 2, 10), holiday="春节", lunar_day=1, weather="晴", temperature_c=18)
result = render(content, snapshot, PANEL_565F, assets)
verify_frame(result, PANEL_565F)
out = Path("data/render-demo")
out.mkdir(parents=True, exist_ok=True)
(out / "calendar.png").write_bytes(result.preview_png)
(out / "calendar.bin").write_bytes(result.frame_bin)
print(result.profile.view_size, result.frame_size, hex(result.crc32))
'@ | .\.venv\Scripts\python.exe -
```

- 在 `Content` 传入 `photo=Path(...).read_bytes()` 切换到照片模板。仅支持静态 JPG、PNG，最多 5 MiB、5000 万像素，长边最多 16384 像素。处理 EXIF、透明背景和等比例居中裁切。标题单行，正文自动折行，超限抛出 `RenderError`，通过 `.field` 定位字段。
- `Snapshot` 由调用方提供本地日期，农历、农历日数字、节气、节日、天气和整数摄氏温度均可选。缺天气显示未知图标，缺农历日不画月相。图标默认取仓库内 `my-love-project/public/weather/`，独立部署时可通过 `Assets(..., icons=...)` 指定素材目录。
- `PanelProfile(model, native_size, rotation)` 由受信任的设备配置提供。角度按观看方向转到原生行序逆时针计算。当前模板为竖版，编码限定现有七色索引、4 bpp、每行偶数像素。行字节数和帧长从原生尺寸推导。面板型号相同也要核对尺寸和方向。7.3 英寸屏后缀、驱动和色码待核实，不能按对角线直接套用测试参数。
- `verify_frame(result, expected)` 要传入目标设备的独立配置。它核对元数据、帧长度、CRC32、颜色码，无法替代固件端校验。5.65 F 正面看排线在左，已由 [M1 定位图](../docs/ai/PROGRESS.md)确认逆时针 90° 映射。示例 BIN 的实机图文效果待验证。

复测可运行 `.\.venv\Scripts\python.exe -m pytest tests/test_frame.py tests/test_rendering.py`。测试默认寻找本机字体，可用 `INK_TEST_FONT` 指定中文字体。无可用字体时，依赖字体的用例会跳过。

## 验证

在 `backend/` 下运行。测试不需要启动 Uvicorn 或连接 ESP32。

```powershell
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
```

Pillow 已锁定供后续使用，当前启动流程不加载旧绘图脚本。
