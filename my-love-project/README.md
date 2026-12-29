# dudu 的小站 · Vue 前端

当前入口为 `src/index.html` 和 `src/main.ts`。Vue 3、TypeScript 和 Vite 沿用本工程的锁文件。配网页样式参考原 `src/components/Banner.vue`、`Edit.vue` 与 `public/style/css/content.css`，从原仓库引用 `public/style/img/headCover.webp`。原素材及 LikeGirl 相关标识保留原出处，仓库内未见单独的封面授权说明，公开分发前需核实。

## 运行

Windows 下在本目录运行 `..\start.cmd` 会构建前端并启动 Python。浏览器直接访问 [小站首页](http://127.0.0.1:8000/)。前端有修改后可在本目录执行 `npm run build`，做类型检查并构建到 `../backend/dist/wifi/`，该目录专用于自动生成的文件。旧 `dist/` 保持原状。

需要热更新时，先在本目录运行 `..\start-python.cmd`，再另开终端在本目录运行 `..\start-vue.cmd`，访问 [Vite 开发页](http://127.0.0.1:5173/)。脚本检测不到 Vite 时会按锁文件安装依赖，端口被占用时会报错。Vite 将 `/api` 转发到 `127.0.0.1:8000`。运行要求和配网码位置见[根目录说明](../README.md#启动网站)。禁止把 Vite 开发服务直接暴露给公网。

## 页面与配网

- 首页 `/` 展示猫咪封面、计时器和五个栏目。点滴、关于、清单和留言目前仅浏览已有静态内容，未迁入历史服务数据和私人照片。
- 礼物页 `/inkscreen` 默认进入 `/inkscreen/edit`。选图、编辑、`/inkscreen/preview` 本地预览和返回都不需要配网。草稿保存在 Pinia 内存中，切换页面保留，刷新清空。当前预览没有调用 Python 绘图或设备发布。
- 点击礼物页右上角的“相框配网”可到 `/inkscreen/wifi`，兼容二维码直达 `/wifi`。未验证可直接返回礼物或首页，离开配网清除凭据并停止轮询。
- `Wifi.vue` 显示验证、等待热点、设置家庭 Wi-Fi、连接进度和结果，提供帮助和退出。
- `useWifi.ts` 使用[配网协议](../docs/device.md#配网-api)中的网页令牌，处理校验、轮询、超时和任务切换。不在前端配置文件或构建变量中填写任何令牌。退出或刷新后需重新输入网页配网码。
- Vite 已关闭 `publicDir`，选择性引用封面、栏目图标与月相素材。项目根部的旧 `index.html` 与 `src/utils/request.ts` 仅供参考。旧页面源码可查 `b5c1e66`。新增 Vue 路由需同步 `backend/app/main.py` 中的 `WEB_ROUTES`。

## 无板联调

完成前端构建和 `backend/` 的 `uv sync --locked` 后，在本目录执行 `npm run test:wifi`。需要本机 Chrome，也可设置 `$env:CHROME_CHANNEL='msedge'` 使用已安装的 Edge。测试通过 playwright-core 启动无头浏览器，以临时数据库、随机令牌和系统分配的本机端口运行 FastAPI，不读取本地 `.env`，不使用常驻服务或真实密码。

桌面和手机视口从首页进入各栏目，验证未配网时编辑、预览、返回均可用，然后执行配网流程，测试客户端代替相框取配置、报告失败和成功。另测提交响应丢失、设备接收窗口关闭、退出登录与横向溢出。只验证浏览器与 Python 之间的行为，真实手机、ESP32 和热点切换仍需实测。
