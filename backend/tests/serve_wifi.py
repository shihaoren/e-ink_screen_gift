"""Serve an isolated, loopback-only backend until the browser test closes stdin."""

import os
import sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import uvicorn


def stop_on_eof(server: uvicorn.Server):
    sys.stdin.read()
    server.should_exit = True


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        os.environ["INK_DATA_DIR"] = directory
        from app.config import Settings
        from app.main import create_app

        config = replace(
            Settings.from_env(),
            calendar_file=Path(directory) / "test-calendar.yml",
            juhe_weather_key="",
            juhe_calendar_key="",
            publish_web_token="",
            publish_device_token="",
        )
        server = uvicorn.Server(
            uvicorn.Config(create_app(config), host="127.0.0.1", port=0, access_log=False)
        )
        Thread(target=stop_on_eof, args=(server,), daemon=True).start()
        server.run()
