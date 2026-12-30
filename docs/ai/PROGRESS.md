# 开发进度

## M1 · 5.65 F 离线测试固件

- 基于 `main` 的 `c2b5063` 新增 `love_gift_esp32/src/m1/main.cpp`。串口手动触发七色色块和两种竖屏方向的定位图，使用固定参考 CRC32，复用驱动的全帧预校验、180 秒间隔、BUSY 超时停机和休眠。上电不会自动刷屏。
- `pio run -c .pio/m1-local.ini -e m1_5in65f` 通过，Espressif32 6.12.0，RAM 6.6%，Flash 20.9%。默认 esptool 4.9.0 缺少 `intelhex`，本机在 Git 忽略的 `.pio/` 下选择了已安装的 esptool 4.5.1 和本地工具链，仓库的 `platformio.ini` 保留原配置。固定帧的 CRC32 已独立计算核对。
- USB 重插后恢复 CH343 的 COM3。执行 `pio run -c .pio/m1-local.ini -e m1_5in65f -t upload --upload-port COM3` 成功，识别 ESP32-D0WD-V3 rev 3.1，已写入区段均通过哈希校验。复位后 115200 串口查询收到 `ready=0 stopped=0 refreshes=0`。
- 实机为微雪 e-Paper ESP32 Driver Board Rev 3 和 5.65 F，USB 供电，2 号 ON。COM3 以 115200 查询 `?`，等到 `ready=1` 后发送单次测试命令。每帧 134400 字节，色块命令 `c` 的输入和目标 CRC32 均为 `9685DD1D`。超时即停测。
- B 档首次测试，复位后等待 BUSY 高电平 5 秒超时，未进入送帧或刷新阶段。用户随后发现屏幕连接有误，并切到 A 档，无法单独判断档位的影响。
- A 档首次测试，串口 RTS 复位解除上次停机，两次等待 BUSY 高电平（复位后、上电后）均为 0 ms。送帧完成，刷新开始阶段等 BUSY 低电平 3 秒超时，`stopped=1 refreshes=0`。用户确认屏幕完全没闪、画面没变。对照[微雪 Rev 3 直连图](https://docs.waveshare.net/assets/images/Epd_esp32_hard_1-9261e8fd333a82afdb6aea8af910a380.webp)，实物照片中屏幕显示面与驱动板元件面朝向一致，用户随后断电检查并重新插紧锁好排线。
- A 档重新插紧、上电后沿用同一固件，七色色块首次完成驱动流程。BUSY 等待时间依次为复位 0 ms、上电 96 ms、刷新开始 0 ms、刷新结束 11286 ms、关电 0 ms。命令发出约 13.7 秒后串口报告休眠，`ready=0 stopped=0 refreshes=1`。用户目视确认七色完整、画面正常。排线接触是此前故障的可能原因。
- 同次启动下，在驱动的 180 秒保护间隔结束后发送 `p`。面板从休眠重新初始化并刷新 90° 竖屏定位图，输入和目标 CRC32 均为 `4D801FAA`。BUSY 等待时间依次为复位 0 ms、上电 96 ms、刷新开始 0 ms、刷新结束 11286 ms、关电 0 ms。发令后约 13.8 秒再次报告休眠，`ready=0 stopped=0 refreshes=2`。

## M3 / M4 · 发布与回执设计，待确认

- 基线 `main` 的 `4420d5f`，保留已有未提交工作。新增 [docs/publishing.md](../publishing.md)，更新 `README.md` 和 `docs/ai/` 下的进度、待确认决策和待办。本轮只写文档，未暂存、提交或推送。
- 核对 `backend/app/preview_api.py` 只返回 PNG，绘图结果已含 BIN。核对 `love_gift_esp32/` 的网络状态机、帧检查与驱动，默认 `m2_wifi` 未接显示，`m1_5in65f` 缺入口。草案建议锁定预览、持久化版本、按帧下载、刷新前核对、断线补报。
- `git diff --check -- README.md docs/ai/DECISIONS.md docs/ai/TODO.md docs/ai/PROGRESS.md` 通过，Git 提示换行转换。PowerShell 检查新文档 8 个本地链接、锚点、行尾空格及图表代码块边界通过。未启动服务、运行应用测试、编译或烧录。方案确认后先做后端与模拟设备闭环。

## M4 · 礼物编辑与配网流程

- 基线 `main` 的 `4420d5f`，保留原工作区。此次只改礼物页相关前端、测试及说明，未改后端、固件、其他栏目、配网协议或全局样式。新增与已有变更均未暂存、提交或推送。
- `my-love-project/src/pages/Inkscreen.vue` 显示制作进度，`src/router/index.ts` 只调整礼物编辑区滚动定位。`src/components/Edit.vue` 和 `src/assets/gift-photo.svg` 提供双端布局、选图及拖放，编辑区下方保留可选配网入口。配网单独显示，验证并等设备就绪后才填写网络。`src/components/Preview.vue` 支持返回和保存当前七色 PNG，发布步骤未开放。
- 在 `my-love-project/` 执行 `npm.cmd run build` 和 `npm.cmd run test:wifi` 通过。`tests/wifi.mjs` 用隔离的 FastAPI 与无头 Chrome 验证编辑区 320、375、390、700、701、768、820、1024、1440 宽布局，桌面和手机视口覆盖空草稿、错误图片、选图、预览、PNG 下载、回退、配网模拟、返回草稿和凭据清除。另测桌面拖放和替换。未测真实手机或相框。下一步核对手机相册与下载体验，按发布方案接入版本保存及相框回执。

## M4 · 礼物页七色预览

- 基线 `main` 的 `4420d5f`。保留开始时的未提交工作。此次前端业务仅涉及 `my-love-project/src/components/Edit.vue` 的礼物提示和 `Preview.vue` 的预览与局部样式。其他页面、全局样式和配网逻辑未改。未暂存、提交或推送。
- `backend/app/api.py` 注册 `preview_api.py` 的 `POST /api/v1/preview`。只收草稿图文，调用当日绘图，返回不缓存的七色 PNG。支持文字超限提示，服务不可用时本地回退和手动重试。刷新页面丢失草稿时提示返回编辑。未保存或发布。
- `backend/` 下 `.venv/Scripts/python.exe -m pytest -o faulthandler_timeout=12 --tb=short` 通过 80 项，保留原有 Starlette 弃用警告 1 条。`tests/test_preview.py` 覆盖图片一致、无写入、内容大小和无效输入。`tests/serve_wifi.py` 隔离本机日历和外部 API 密钥。
- `my-love-project/` 下 `npm.cmd run build` 通过。修复 `tests/wifi.mjs` 新增变量重名后，`npm.cmd run test:wifi` 通过。无头 Chrome 1440 × 900、390 × 844 和 320 × 640 验证适配，覆盖文字与照片、缩放、超限、断网回退、重试、返回及原配网流程。未连接真实手机、真实天气或面板，未变更常驻服务。下一步真机核对，公网部署前先确定预览访问控制。

## M3 · 聚合天气、节假日与特殊日期已接入 Python

- `main` 基线 `4420d5f`，保留此前未提交变更。新增 `backend/app/services/juhe.py`、`calendar_config.py`、`calendar.py`，由 `app/config.py` 和 `app/main.py` 配置并创建 `app.state.calendar`。按需获取当日快照，两个来源独立缓存和降级。绘图 `models.py`、`layout.py` 增加特殊日期优先级和蛋糕、烟花图标。未新增公开查询接口，Vue 尚未接入七色预览。
- `backend/pyproject.toml`、`uv.lock` 锁定 PyYAML 6.0.5。更新 `backend/.gitignore`、`start-python.cmd`、两个空白配置模板和[本机配置说明](../../backend/README.md#天气和私人日期)。本机只追加两个空密钥字段并创建空白日期配置，未动原配网值。`git check-ignore` 和 `git ls-files` 确认两份真实文件忽略且未跟踪。
- `backend/` 下 `.venv/Scripts/python.exe -m pytest -o faulthandler_timeout=12 --tb=short` 在沙箱外通过 68 项，保留 Starlette 弃用警告 1 条。`tests/test_calendar.py`、`tests/test_rendering.py` 新增模拟 HTTP、缓存、异常脱敏、闰日、冲突和图标渲染测试。用 `uv run --offline --cache-dir .uv-cache --locked --env-file .env python -m app.render_today --font C:/Windows/Fonts/msyh.ttc` 验证空密钥可生成 134400 字节帧，另目视核对两张虚构日期样例。未联网请求聚合、未实测设备或运行完整启动脚本。
- Ruff 检查与格式通过，原有读取异常的 `app/main.py` 和 `tests/test_web.py` 由 Python 读取再经标准输入检查。此机 `git diff --numstat -- app/main.py` 异常退出，已通过 Python 比对 HEAD，只有预期的导入与注册两行变化，`tests/test_web.py` 内容与 HEAD 相同。未暂存、提交或推送。下一步用用户配置联调真实请求，接入 Vue 七色预览。

## M3 · Python 离线七色绘图已实现

- 基线 `main` 的 `4420d5f`，本地跟踪引用一致，未联网核实。保留先前首页修复等工作区变更。新增绘图代码、测试和文档未暂存、提交或推送。核对旧代码、14 个图标和 154 份历史帧的结果见[绘图接手记录](../code-inventory.md)。
- `backend/app/rendering/` 的 `models.py` 定义面板、内容与快照，`renderer.py` 提供 `render()`，`layout.py`、`typography.py`、`photo.py` 处理两种模板、折行和裁切，`palette.py`、`frame.py` 生成同源七色 PNG 与原生 BIN 并支持 `verify_frame()`。未新增依赖，没有修改固件、HTTP 或 Vue。更新根目录、后端 README 和 AI 交接文档。
- 在 `backend/` 执行 `.venv/Scripts/python.exe -m pytest -o faulthandler_timeout=12 --tb=short`。沙箱内 FastAPI 的 socketpair 阻塞，沙箱外全量 43 项通过，含 `tests/test_frame.py` 和 `tests/test_rendering.py` 共 32 项新增测试。保留 Starlette 对 httpx 的 1 条弃用警告。覆盖四个方向、不同尺寸、同长度错型号、逐像素还原、损坏数据和排版异常。
- `ruff check` 和 `ruff format --check` 对绘图包及两份新测试通过。全量 Ruff 直接读取原有 `app/main.py`、`tests/test_web.py` 报非 UTF-8，Python 读到的字节均与 HEAD 一致，用标准输入单独交给 Ruff 通过，其余文件检查通过。未改这两个文件。
- 本机复跑[离线示例](../../backend/README.md#离线生成日历)得到 448 × 600 PNG 和 134400 字节 BIN。另目视检查合成图、纯文字及 480 × 800 模拟预览。模拟尺寸仅验证扩展能力，未确认 7.3 英寸屏。样例和字体不随 Git 同步。
- 下一步接入日期天气与网页七色预览，再按同一版本发布。部署前核实字体和图标许可。未接实机，实际朝向、清晰度和显色仍需验证。

## 2026-12-30 · 原站样式与首页图片

- 当前基线为 `main` 的 `4420d5f`，本地跟踪引用一致，未联网核实。该版本已恢复原站页面，配网嵌在“秘密”礼物页的 WiFi 卡片。保留原组件、配色、素材、动画和操作。后续仅做必要的响应式适配与新增功能。
- 本机复现 Vite 单独启动时的两处故障。爱心和五个栏目图标返回 HTML，头像代理因 8000 未启动而返回 500。`my-love-project/src/components/Banner.vue`、`Card.vue` 和 `src/main.ts` 改用模块导入公共图片与标签图标。`vite.config.ts` 仅向本机提供三处固定图片，与 FastAPI 路径一致。`src/assets/site.css` 消除标准模式给头像、波浪额外留下的 12 像素间隙。未修改原工程和私人图片。
- 在 `my-love-project` 执行 `npm.cmd run build` 与 `npm.cmd run test:wifi` 通过。`tests/wifi.mjs` 新增开发和构建两种首页的图片解码与缺图回退检查。桌面和手机视口模拟配网通过。另在无常驻 Python 的 5173 实测封面、双头像、爱心和五张卡片图标解码成功，320、375、390、768、820、1024、1200、1440 宽的首页和礼物编辑页均无横向溢出。外部字体请求在验证时已拦截。未测真机。
- 本次修复未暂存或提交。`git status` 另列出 `backend/app/main.py` 和 `backend/tests/test_web.py`，Python 读取内容与 HEAD 相同，不重置。换机需单独同步本机图片，再复测双头像与“点点滴滴”。真实热点与七色绘图仍待验证。

## 2026-12-29 · 首页和礼物页

- 基于 `main` 的 `b5c1e66`，本地跟踪引用一致，未联网核实。开始时工作区干净。改动未暂存、提交或推送。
- 用户明确首页可直接浏览，配网是礼物页可选功能。Vite 入口由独立配网页调整为 `my-love-project/src/index.html`、`main.ts` 和 `router/index.ts`。恢复首页、计时器和五个栏目。`pages/Inkscreen.vue` 下可编辑、预览、进入配网并返回。Pinia 仅在内存保留图文。其他栏目先展示静态内容，不接旧站或私人素材。启动脚本显示首页地址。
- `backend/app/main.py` 按清单处理网页直达和刷新，保留 `/wifi`，未知路径仍返回 404。确认没有待处理的配网后，重启之前的本机服务，解决旧进程直接刷新礼物页返回 404 的问题。
- `npm run build`、`npm run test:wifi` 通过，浏览器覆盖 1440 和 390 宽的站内导航、无配网请求、选图、文字、预览、返回、模拟设备和异常重试。另在 320 宽拦截全部 API，核对 Vite 与 FastAPI 页面、返回和刷新通过。最后调整标题、留言入口文案和农历排版后再次构建通过，未获准重复运行浏览器测试。后端 pytest 10 项通过，Starlette 既有弃用警告 1 条，Ruff 检查和格式通过。未接实机。后续验证真实热点、七色绘图和发布。

## 2026-12-29 · Windows 启动脚本

- 在 `main` 的 `0b49e63` 及前述未提交配网页基础上新增根目录 `start.cmd`、`start-python.cmd`、`start-vue.cmd`，更新根目录与两端 README。未改配网业务和固件，未暂存、提交或推送。
- 从 `docs/` 运行 `..\start.cmd`，Vue 类型检查及构建通过，复用已运行的 Python，`/wifi` 返回 200，已有 `.env` 修改时间未变。单独运行 `..\start-vue.cmd`，验证 5173 开发页、健康检查代理和无令牌请求 401。已关闭测试 Vite，原 8000 服务保持运行。
- 在含空格的临时目录中复制后端源码、锁文件与 Python 启动脚本，仅将副本端口换为 18293。用本机 uv 缓存验证无环境和配置时首次启动，自动创建虚拟环境、随机配置与 SQLite，健康检查和授权查询通过。未在全新电脑验证联网安装。换机按[启动配网页](../../README.md#启动网站)操作。

## 2026-12-29 · M2 Vue 配网与同源运行

- 根仓库 `main`，开始时 HEAD 为 `0b49e63`（已含上一阶段配网代码），与本地 `origin/main` 引用一致，未联网核实远端。开始前工作区干净，本轮修改尚未暂存、提交或推送。未改固件和旧图文组件。
- `my-love-project/src/wifi/Wifi.vue` 与 `useWifi.ts` 接入网页验证、设备等待、家庭网络提交、进度、失败重试和退出。沿用猫咪封面、波浪边、方格与绿色按钮。`vite.config.ts` 隔离旧入口与 public 私人素材。`backend/app/main.py` 在 `/`、`/wifi` 提供页面，只挂载 `backend/dist/wifi/assets/`。接口与数据库结构不变。
- 本机 Node 26.15.1，按 npm 锁安装，新增开发依赖 playwright-core。`npm run build` 通过（含 Vue 类型检查）。`npm run test:wifi` 用 `tests/wifi.mjs` 与 `backend/tests/serve_wifi.py` 启动独立本机 FastAPI 服务，无头 Chrome 1440 × 900、390 × 844 均通过，另查 320 宽布局。覆盖错误令牌、等待设备、UTF-8 长度、热点同名、失败重试、成功、旧任务和 409。模拟重试时 POST 响应丢失曾误标为上次成功，已修复重新查询时的编号更新，复测通过且未重发。Vite 开发入口、封面和 API 代理另用 360 宽验证通过。
- 在 `backend/` 执行 `.venv/Scripts/python.exe -m pytest -o faulthandler_timeout=10`，10 项通过，保留 Starlette 对 httpx 的 1 条弃用警告。新增 `tests/test_web.py` 覆盖静态路由、缺少构建和 API 隔离。Ruff 检查和格式检查通过。Git 原有 Vue 文件为 CRLF，按 `git -c core.whitespace=cr-at-eol diff --check` 核对。
- 本机已按[启动步骤](../../README.md#启动网站)生成只供本机使用的随机测试配置，启动单进程 Uvicorn，验证网页、健康检查、401 和已授权状态查询。验证时未接设备，状态为 `idle`。测试配置、数据库、截图和构建产物均忽略，换机需重建。未部署公网、未接实物。下一步核实域名、证书与正式配置，完成屏幕引导图、板级构建和真实手机热点测试。

## 2026-12-22 · M2 Python 配网 API

- 在 `backend/app/wifi_api.py` 增加网页提交与查状态、ESP32 拉取与上报。固件原有路径、字段与成功状态码兼容。网页与设备分令牌，配置响应固定长度且不可缓存。`backend/app/services/wifi.py` 在进程内保存短期候选，SQLite 仅存递增编号、状态、原因和时限。
- 在 `backend/` 执行 `.venv/Scripts/python.exe -m pytest -o faulthandler_timeout=10`，8 项通过，Starlette 有 1 条已有测试依赖弃用警告。测试覆盖并发一次性领取、权限、错误响应脱敏、状态推进、旧回执、过期、重启与 SQLite 内容。Windows 沙箱的 socketpair 卡住，获准后在沙箱外用进程内客户端运行。Ruff 检查和格式检查通过。
- 新增 [旧 Python 接手记录](../code-inventory.md)。整理脚本入口、绘图输入字段和历史样本对照，不导入旧凭据或图片。后续确认绘图迁移范围。
- Python API 已可接模拟设备。Vue 页面、公网部署、板级编译、实机和屏幕引导待做。保留已有 ESP32 工作区修改，未暂存、提交或推送。

## 2026-12-22 · M2 ESP32 配网和断网恢复

- 用户确认 Python 后续上公网。基于 `main` 的 `f26715b` 开发，仅改设备端和文档，未提交或推送。默认构建切到 `m2_wifi`，隔离旧联网入口和暂停中的显示工作。
- `love_gift_esp32/src/m2/WifiFlow.h`、`WifiFlow.cpp` 实现首次配网、重连、试连、回退和结果补报。`ConfigReply.h` 校验下发字段，`main.cpp` 适配 Wi-Fi、HTTPS、校时及 NVS。`include/GiftConfig.example.h` 提供空模板。私有头文件已由子目录 `.gitignore` 排除。协议见 [设备文档](../device.md)。
- 已运行 `python -m platformio project config --json-output` 核对默认环境和源文件过滤。`python -m platformio pkg install -e m2_wifi` 在沙箱内下载失败，未获准在外部下载。未完成板级构建，未烧录、连接旧接口或实测网络。Python 与 Vue 未变更。
- 主机验证使用已有 ArduinoJson 7.4.2。Zig 0.13.0 默认 C++ 驱动构建运行库遇到缓存写入错误，改用其 Clang 前端，以 `-std=c++11 -Wall -Wextra -Werror` 编译 `src/m2/WifiFlow.cpp`、`test/wifi/test_main.cpp`，用 LLD 和本机运行库链接，运行 `.pio/wifitest.exe` 返回 0。测试覆盖错误和重复配置、首次连接、断网与计时回绕、旧网恢复、试连中重启、服务超时、写入失败、旧回执与新任务冲突。未覆盖 Arduino 硬件适配层。通用复测命令见[设备文档](../device.md)。
- 下一步先完成板级编译，接入公网配网接口。当前仅输出串口状态和引导标志，尚不驱动屏幕。M1 仍暂停。

## 2026-12-22 · 配网设计，显示调试暂停

- `main` 的 init 已提交为 `f26715b`。本次按单台礼物的使用方式更新 [配网设计](../device.md)、README、AGENTS 与交接文档。仅讨论流程，未改配网代码、未启动服务、未实测。后端仍仅有健康检查。
- 用户确认画面内容完整、方向不对。此前只读核对本地 154 对 BMP 与 BIN，按七色索引解包后逐像素一致。132 份七色 PNG 逆时针旋转 90° 后与 BMP 一致，另 22 份 RGBA 原图未直接匹配。尚不能确定实物应选哪个方向。
- 前一阶段留下未提交的 `love_gift_esp32/platformio.ini`、`include/Frame565.h` 与 `src/utility/EPD_5in65f.cpp`、`.h`。M1 目标缺 `src/m1/main.cpp`，旧下载器仍调用旧驱动接口。**目前不可直接烧录**，待恢复显示任务时先补齐并构建。

## 2026-12-22 · 项目 init

**首版只做初始化。** `backend/pyproject.toml` 和 `backend/uv.lock` 管理依赖。`backend/app/main.py` 的 `create_app()` 启动时通过 `config.py` 和 `database.py` 初始化空 SQLite。`api.py` 只提供 `GET /api/v1/health`。服务和绘图包暂为空，未迁入绘图、示例路由、设备逻辑或业务表。另更新根目录与后端的忽略规则、README、AGENTS 和四份交接文档。

| 位置 | 本次检查结果 |
| --- | --- |
| 根目录 | init 前 `main`，HEAD `1cda0ea`，本地跟踪引用 `origin/main` 同一提交。未联网核实远端。用户自行提交。 |
| `love_gift_esp32/`、`my-love-project/` | 现有旧固件与 Vue 源码不改动。含凭据的 `src/InitWifi.cpp`、交换文件、私人头像与照片留本机。换机后旧固件缺配网实现，不能直接完整构建。 |
| `epaperCreate/` | 初查独立仓库 `master`、`67baf8b`，有修改、删除与未跟踪文件。复查时 `.git` 已不可见，`git -C epaperCreate rev-parse --show-toplevel` 指向根仓库，脚本仍在且未跟踪。变化原因和独立历史保存位置待确认。本轮未操作其文件或版本历史。 |
| `dst-server/` | 与 `epaperCreate/` 均含敏感配置，init 忽略这两个本地参考目录。 |
| `frontend/`、旧设计文档 | 工作区已缺失，按当前工作区整理首版。整理前的 Git 索引已在本机备份，无法随 Git 同步。提交 `1cda0ea` 可查 `docs/architecture.md`、`docs/device.md` 历史版本。 |

### 当前源码线索

- `love_gift_esp32/platformio.ini` 仅见 `esp32dev`。`src/inkScreen.cpp` 的 `initInkScreen()` 在下载返回成功后调用 `loadDataBin()`。在 `src/BinFileDownloader.cpp`，HTTP 异常或短下载可能被当作成功，逐行读文件未核实实读长度，BUSY 等待没有超时。尚未验证与用户花屏的因果关系。
- `my-love-project/src/components/Edit.vue` 的 `goPreview()` 允许仅文字预览，`Preview.vue` 的 `exportImage()` 要求图片且将标题和正文拼入文件名。旧 Wi-Fi 表单不应接入新服务，真实发布待设计。
- `dst-server/src/main/java/com/jimmy/dstserver/task/EpaperTask.java` 可追查外部调用。`epaperCreate/ImgCreate.py` 的 `connection()`、`buffImg()` 可参考排版与高低四位打包，需后续以固定输入验证。

### 本轮验证范围

- 执行 `git status -sb`、`git branch -vv`、`git log -3 --oneline`、`git diff --stat`、`git diff --cached --stat` 和 `git show :路径` 核对版本，静态查阅源码和[微雪手册](https://www.waveshare.net/wiki/5.65inch_e-Paper_Module_%28F%29_Manual)。
- 在 `backend/` 验证 Python 3.13.17、SQLite 3.50.4。执行 `uv sync --locked`、`uv run --offline --locked ruff check .` 和 `uv run --offline --locked ruff format --check .` 通过。
- Windows 沙箱阻塞 asyncio 的本机 socketpair，获准在沙箱外运行 `uv run --offline --locked pytest`。`tests/test_init.py` 3 项通过，覆盖空库启动、保留已有库、库缺失返回 503。Starlette 对测试用 httpx 报 1 条弃用警告，后续升级测试依赖时处理。
- 只在进程内做初始化测试。未启动常驻服务、运行旧脚本、联调 Vue、编译旧固件、烧录或接触实机。未提交、未推送。

## 历史 M1 记录 · 仅适用于原工作区

原记录列出独立仓库 `ink_screen`（`master` · `1afdc0b`）、`pythonCreate`（`master` · `bd458f8`）和 PHP 参考库 `like-girl-v5.2.0`（`7efff9a`）。当时 M1 源码尚未提交，仅检出该基线不能保证取回测试固件。

- 当时在 `ink_screen/` 执行 `python -m platformio run -e m1_5in65f` 退出码 0。环境为 PlatformIO Core 6.1.19、Espressif32 6.12.0、Arduino-ESP32 2.0.17、Xtensa 8.4.0+2021r2-patch5、`esp32-s3-devkitm-1` 8 MB 预设。静态 RAM 153336 字节，程序分区占用 283657 字节，产物 284016 字节。仅依赖 SPI，未编入旧联网与 7.3 驱动。
- 原文件为 `ink_screen/platformio.ini`、`src/m1/epd_5in65f.h`、`src/m1/epd_5in65f.cpp` 和 `src/m1/main.cpp`。历史实现使用内部 RAM、SPI 模式 0、2 MHz，带长度和颜色校验、BUSY 超时与休眠。自动两帧后可通过串口 115200 的 `c`、`p` 补测。旧保护计时仅在同次启动内有效。
- 当时复算七色色块 CRC32 为 `9685DD1D`，四角图为 `F4635113`，仅适用于原图案。旧盘点另有合成索引像素打包测试，未覆盖当前绘图链路。**没有实机验收结论。**

下一步见[接手清单](TODO.md)。换机后先核实源码、分支和未提交改动，不能把历史编译通过写成本地复现。
