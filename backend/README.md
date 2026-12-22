# Python 服务 · init

首版仅提供 FastAPI 启动入口、健康检查和空 SQLite 文件。没有业务表、绘图接口、设备通信或旧站请求。

## 本机启动

准备 Python 3.12 或更高版本及 uv。本轮验证使用 Python 3.13。SQLite 由 Python 标准库提供，不需要另装数据库服务、创建账号或导入 SQL。

从根目录执行以下命令。首次同步需要联网下载锁定依赖。

```powershell
Set-Location backend
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000
```

启动后访问 [健康检查](http://127.0.0.1:8000/api/v1/health)。新库预期返回 `{"status":"ok","schema_version":0}`。健康检查只读，运行时数据库丢失将返回 503。按 Ctrl+C 停止本地服务。

## 目录和数据

| 路径 | 责任 |
| --- | --- |
| `pyproject.toml`、`uv.lock` | 维护依赖及版本锁，换机重新同步，不复制虚拟环境 |
| `app/main.py`、`app/api.py` | 应用工厂、启动生命周期、HTTP 路由 |
| `app/config.py`、`app/database.py` | 数据目录、SQLite 初始化与只读检查 |
| `app/services/`、`app/rendering/` | 预留业务服务和绘图模块，当前仅有包声明 |
| `tests/` | 用临时目录和进程内客户端验证初始化 |
| `data/screen.sqlite3` | 首次启动自动创建，仅存本机 |

可用环境变量 `INK_DATA_DIR` 指定独立数据目录，相对路径从 `backend/` 解析。不要指向其他项目或旧服务的数据库。两台电脑默认各自建空库。切换分支前另行备份本地数据。首个业务版本再引入建表与迁移。

## 验证

在 `backend/` 下运行。测试不需要启动 Uvicorn 或连接 ESP32。

```powershell
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
```

Pillow 已锁定供后续使用，当前启动流程不加载旧绘图脚本。
