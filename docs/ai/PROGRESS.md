# 开发进度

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
