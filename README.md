# dudu 的小站 · 微雪七色墨水屏

用手机或电脑编辑照片和文字，预览带日历、天气的七色画面，确认后交给 ESP32 显示。首测面板为微雪 **5.65inch e-Paper Module (F)**。

**打开网站即可浏览，不需要配网码或在线相框。** 首页点击“秘密”直接进入礼物编辑区，选照片或写文字后点“预览效果”，可返回编辑或保存七色 PNG。首次设置相框或更换家庭 Wi-Fi 时，再使用编辑区下方的“相框配网”。发布到相框尚未开放。

草稿在当前标签页内存中保留，切换到预览或配网再返回仍可继续编辑。刷新或关闭页面会清空草稿。其他栏目展示已有静态内容，清单和留言暂未接入写入功能。Python 支持照片和纯文字日历，可配置[聚合天气、节假日、生日与纪念日](backend/README.md#天气和私人日期)。礼物页点击“预览效果”会将图文发送到本站生成七色 PNG，可放大查看，服务不可用时保留本地预览。真实密钥联调、发布和实机验证待完成。

## 启动网站

Windows 上准备 Node.js（20.19+ 的 20.x 或 22.12+）、Python 3.12+ 和 uv。首次运行需要联网下载依赖。SQLite 随 Python 提供。

**直接使用**时，双击根目录的 [start.cmd](start.cmd)，或在根目录执行 `.\start.cmd`。等构建完成、Python 启动后，打开[小站首页](http://127.0.0.1:8000/)。脚本会先构建 Vue，再由 FastAPI 同源提供网页和接口，此时无需单独启动 Vite。

**开发调试**时，在根目录打开两个 PowerShell 窗口，分别运行以下脚本。

| 命令 | 用途 | 访问地址 |
| --- | --- | --- |
| [`.\start-python.cmd`](start-python.cmd) | 启动 FastAPI，首次运行生成测试配置和数据库 | [健康检查](http://127.0.0.1:8000/api/v1/health) |
| [`.\start-vue.cmd`](start-vue.cmd) | 启动 Vite，页面热更新，`/api` 代理到 8000 | [开发首页](http://127.0.0.1:5173/) |

只预览页面时可单独运行前端。若 5173 被占用，请以 Vite 打印的地址为准。双头像和点滴照片使用[本机素材](my-love-project/README.md#本机图片)，缺失时显示原站爱心。私人图片不随 Git 同步，也不进入构建目录。

在对应窗口按 Ctrl+C 停止服务。若脚本提示 Python 已在运行，可以直接使用原服务。修改后端代码、`.env` 或在 Python 启动后首次构建网页时，需要重启原服务。只构建前端可执行 `.\start-vue.cmd build`。换机或前端依赖锁变化时可用下面的手动步骤重装依赖。

<details>
<summary>手动安装和启动命令</summary>

在项目根目录用 PowerShell 执行。已有构建和本机配置时，进入 `backend/` 执行最后一行即可。

```powershell
Set-Location my-love-project
npm.cmd ci --ignore-scripts --replace-registry-host=always --registry=https://registry.npmjs.org/
npm.cmd run build
Set-Location ../backend
uv sync --locked
if (!(Test-Path .env)) {
    uv run --locked python -c "from secrets import token_urlsafe; open('.env','x',encoding='utf-8').write('INK_WIFI_WEB_TOKEN='+token_urlsafe(32)+'\nINK_WIFI_DEVICE_TOKEN='+token_urlsafe(32)+'\nINK_WIFI_HOTSPOT_SSID=DuduSetup\n')"
}
uv run --locked --env-file .env uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

</details>

## 可选的相框配网

在[礼物页](http://127.0.0.1:8000/inkscreen/edit)点击“连接网络”，或通过设备二维码进入 [配网直达页](http://127.0.0.1:8000/wifi)。配网时粘贴本机 `backend/.env` 中 `INK_WIFI_WEB_TOKEN` 等号右侧的值。网页码仅向使用者私下提供。设备令牌和引导热点名留给[固件配置](docs/device.md)。联调前把示例热点名改为固件使用的名称。不要把家庭密码写入配置文件。

没有设备轮询时，验证后停在“等待相框上线”。无板可运行[浏览器模拟测试](my-love-project/README.md)。上述地址仅供电脑本机使用，手机开热点后和相框都需访问同一公网 HTTPS 站点。未部署到公网。首次启动自动创建 `backend/data/screen.sqlite3`，无须安装 SQLite 服务。构建产物、本机配置与运行数据不随 Git 同步。

| 接手时想了解什么 | 从这里开始 |
| --- | --- |
| 项目规则、改动范围与 Git 安全 | [AGENTS.md](AGENTS.md) |
| 网页开发、接口和启动配置 | [Vue](my-love-project/README.md) · [FastAPI](backend/README.md) · [配网协议](docs/device.md) |
| 需求、业务边界、验收标准 | [项目上下文](docs/ai/CONTEXT.md) |
| 哪台电脑上有什么、实际做过哪些验证 | [进度与历史记录](docs/ai/PROGRESS.md) |
| 选型理由和待定方案 | [技术决策](docs/ai/DECISIONS.md) |
| 下一次设计讨论和后续实验 | [优先级清单](docs/ai/TODO.md) |
| 旧 Python 复用分析、面板扩展和离线测试 | [绘图接手记录](docs/code-inventory.md) |
| 聚合天气、节假日和私人日期 | [本机配置与当日预览](backend/README.md#天气和私人日期) |

## 从旧系统到一个 Python 服务（目标架构）

旧链路由 Vue 提交内容，Java 负责业务处理、调度并调用 Python 绘图和外部转换程序，ESP32 下载文件后送屏。目标是让 Python 直接处理请求、绘图与存储，部署时只运行一个应用服务。

| 模块 | 首版设计 |
| --- | --- |
| Vue 3 | 手机和电脑共用编辑、预览、确认发布与设备状态页面。构建后的静态文件由 Python 同源提供。 |
| Python · FastAPI + Pillow | 接收图片和文字，获取日历与天气数据，在进程内排版并量化一次，生成预览 PNG 与设备 BIN。 |
| SQLite + 本地文件 | 数据库存设备、内容版本、发布记录和刷新回执。原图、预览与帧文件单独存放，备份时一起恢复。 |
| ESP32 | 先连手机临时热点，从新服务取回网页提交的家庭 Wi-Fi。日常主动检查内容，校验完整帧，按面板时序刷新、休眠并回报结果。 |

**[发布与相框回执设计草案](docs/publishing.md)（待确认，尚未实现）**

用户编辑 → Python 生成七色预览和对应帧 → 用户确认该版本 → ESP32 拉取并校验 → 刷新完成后回报。

确认时沿用同一次绘图的 PNG 和 BIN，草稿不下发。相框离线时保留最新目标，已开始的刷新允许完成。网页分别显示已发布、等待刷新、驱动完成、失败或结果待确认。回执只能说明驱动执行结果，画面是否正确仍需实物核对。后续自动更新只读取已发布内容。

## 当前工作区能找到什么

下表对应本次检查时的文件。换机后先查 Git，暂存和未跟踪内容可能在另一台电脑上缺失。

| 位置 | 已核对的用途 | Git 状态与边界 |
| --- | --- | --- |
| [backend](backend/README.md) | 新 Python 工程，`app/main.py` 提供网站页面、健康检查与配网 API。 | 仅挂载前端构建资源和已知页面路径。启用配网后 SQLite 留存编号和状态。 |
| [love_gift_esp32](love_gift_esp32/platformio.ini) | 默认 `m2_wifi` 只编译 [src/m2](love_gift_esp32/src/m2/) 的网络逻辑。`m1_5in65f` 提供 [5.65 F 串口离线测试](docs/ai/CONTEXT.md#m1-离线验收)。另有历史 `esp32dev`。 | [私有配置模板](love_gift_esp32/include/GiftConfig.example.h) 留空时禁用联网。新目标无需旧的 `src/InitWifi.cpp`，不接旧站。 |
| `epaperCreate/` | `ImgCreate.py`、`DayCreate.py` 等提供旧绘图参考。 | 含本地配置、密钥与素材，整个目录仅留本机。换机前单独核实安全备份。 |
| `dst-server/` | 旧 Java 后端。可查 `EpaperTask.java` 和 `EpaperStatusController.java` 梳理调度与状态。 | 含私密配置，仅留本机，不直接运行。 |
| [my-love-project](my-love-project/README.md) | Vite 从 `src/index.html` 启动 Vue Router。礼物页 `src/pages/Inkscreen.vue` 包含编辑、预览和配网子路由。 | 构建沿用 `backend/dist/wifi/`，不复制整个 public 目录。禁止直连旧接口。 |

历史记录中的 `ink_screen/`、`pythonCreate/`、`frontend/` 等目录在当前工作区未见。此前的 M1 编译结果只适用于原固件，详见[历史验证](docs/ai/PROGRESS.md)。原设计可用 `git show 1cda0ea:docs/architecture.md` 和 `git show 1cda0ea:docs/device.md` 查阅。

## 如何定位花屏

[微雪 5.65 F 手册](https://www.waveshare.net/wiki/5.65inch_e-Paper_Module_%28F%29_Manual)给出的全刷时间约为 33 秒，刷新中闪烁属正常现象。排查时重点记录**刷新结束后**是否仍有条纹、缺行、残影或错位，以及每次异常位置是否相同。

- 原生画面为 600 × 448，每像素 4 位，左像素在高四位。每行 300 字节，一帧 **134400 字节**。索引 0–6 依次为黑、白、绿、蓝、红、黄、橙。
- 按手册建议，实际刷新至少间隔 180 秒，正常使用时每 24 小时至少刷新一次。空闲时屏幕休眠或断电，唤醒后重新初始化。检查更新和实际刷屏分别计时。
- 旧固件的 `downloadAndSaveFile()` 在 HTTP 异常或下载提前结束时仍可能返回成功。`readDataFromPosition()` 没有核实读取字节数，`loadDataBin()` 仍按整行发送。短读可能让上一行的数据留在缓冲区。**这是静态检查发现的风险，尚未证实为花屏原因。**

后续获准做实机测试时，先核对板卡、驱动板、接线和供电，再按以下顺序逐步引入变量。

| 对照试验 | 如何判断下一步 |
| --- | --- |
| ① 离线显示七色色块和四角定位图，覆盖休眠再唤醒 | 若仍异常，优先核对供电、排线、SPI、BUSY 和初始化时序。 |
| ② 通过网络传送与离线测试完全相同的帧 | 对比服务端与送屏前的长度和 CRC32。截断、校验失败或非法颜色都应在初始化屏幕前被拒绝。 |
| ③ 换成 Python 生成的图文日历 | 解包 BIN 并还原方向，逐像素比对七色 PNG，再核对实机方向和四边。 |

## 开发进度

| 阶段 | 当前状态 | 验收重点 |
| --- | --- | --- |
| M0 工程初始化 | Python 初始化 3 项测试通过，Ruff 检查通过 | 固定目录与锁文件，后续在现有结构内开发 |
| M1 离线显示 | 5.65 F 在 A 档重新插紧排线后完成首次刷新并发送休眠指令，用户确认七色完整、画面正常，见[实测记录](docs/ai/PROGRESS.md) | 验证四角定位、休眠唤醒及至少三轮重复性 |
| M2 手机热点引导 | Vue 双端视口与 FastAPI 模拟设备联调通过，ESP32 主机状态机测试通过 | 验证板级构建、真实手机热点、掉电重连和屏幕引导 |
| M3 Python 与设备 | 七色 PNG 与 BIN 逐像素比对、聚合模拟接口和私人提醒通过，后端 80 项测试通过 | 真实密钥验证、发布和设备取帧，实机验证坏帧拒收与回执 |
| M4 Vue 双端内容流程 | 礼物编辑、七色预览、保存 PNG、可选配网和失败重试通过双端视口验证 | 真机确认触屏体验，接入发布和状态查询 |
| M5 长期运行 | 待验证 | 跨日、断网恢复、刷新间隔和备份恢复 |

## 两台电脑如何接续

1. 离开前更新上方四份交接文件，写明分支、提交号、改动路径、实际测试和下一步。根仓库和独立仓库分别检查。
2. 经明确授权后，按路径核对暂存内容、提交并推送。先审查本地配置、凭据、私人图片和临时文件。只保存在工作区或暂存区的内容无法通过另一台电脑拉取。
3. 到另一台电脑先看 `git status -sb`、`git branch -vv`、`git remote` 和 `git log -3 --oneline`。确认仓库、分支和改动后，按用户要求在安全时使用 `git pull --ff-only`。有分歧先保留双方版本。
4. 读 [AGENTS.md](AGENTS.md) 和[进度](docs/ai/PROGRESS.md)，按[待办](docs/ai/TODO.md)继续。开发上下文由 Git 保存，运行数据、私密配置和素材另行保管。
