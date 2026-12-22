# 旧 Python 绘图接手记录

旧参考目录为 `epaperCreate/`，目前只保存在本机。另一台电脑可以通过这份记录恢复技术上下文。有需要的旧素材或脚本须通过已有的私密备份获取。当前阶段同步源码位置、输入字段和历史验证结果，实际绘图迁移待后续确认。

| 参考位置 | 可复用线索 | 迁移前检查 |
| --- | --- | --- |
| `epaperCreate/DayCreate_new.py` 的 `GenerateDay.get_date()`、`get_img()`、`get_city_weather()` | 旧流程用 `date`、`month`、`day`、`week` 表达日期，`title`、`digest`、`img` 表达图文，`weather`、`luCount` 辅助决定天气与月相素材 | 网络和文件选择与排版分开。用固定日期和合成天气测试，外部地址、密钥和本机路径留在原目录 |
| `epaperCreate/ImgCreate.py` 的 `resize_and_crop()`、`connection()` | 按竖版日历组织照片、文字、日期和图标 | 先确认新模板保留哪些位置，核对中文字体许可、裁剪、空图片及长文字 |
| 同文件的 `dithering()`、`buffImg()` | Pillow 七色量化，每两个像素打包成一字节 | 从同一组索引像素出预览与 BIN，校验每个颜色码和帧长 |
| `epaperCreate/ImgRotate.py` 的 `Img_rotate()` | 历史流程把竖版 PNG 逆时针转 90° 后导出 BMP | 确认设备安装方向和现有翻转职责，只做一次方向映射。新应用在 Python 内直接生成 BIN |
| `epaperCreate/ImageProcessor.py` 和 `ImgCreate73f.py` | 分别保留 BMP 转换及 7.3 英寸的参考 | 单独核对型号，防止把 7.3 参数或另一个量化路径带进 5.65 F |

当前确认的规格是 448 × 600 竖版画布，面板原生 600 × 448，BIN 每行 300 字节、每帧 134400 字节，每字节左像素为高四位。对应索引依次为黑、白、绿、蓝、红、黄、橙。过去抽查 154 对 BMP 与 BIN，解包后全部逐像素一致，其中 132 份七色 PNG 逆时针转 90° 后与原生 BMP 一致。另 22 份是 RGBA 原图，直接旋转比较未匹配。实机上沿方向仍待四角图校准。

下一阶段在 `backend/app/rendering/` 中用合成照片、固定日期、七色色条和四角标记复现输出，先比较索引、方向、PNG 和 BIN，再讨论排版美术调整。旧脚本含网络请求和 `os.chdir()`，保留为静态参考。私人图片、旧配置和旧转换程序留在本机。
