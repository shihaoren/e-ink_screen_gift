"""Serve an isolated, loopback-only backend until the browser test closes stdin."""

import os
import sys
from tempfile import TemporaryDirectory
from threading import Thread

import uvicorn


def stop_on_eof(server: uvicorn.Server):
    sys.stdin.read()
    server.should_exit = True


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        os.environ["INK_DATA_DIR"] = directory
        server = uvicorn.Server(
            uvicorn.Config("app.main:app", host="127.0.0.1", port=0, access_log=False)
        )
        Thread(target=stop_on_eof, args=(server,), daemon=True).start()
        server.run()
