# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


import asyncio
import signal
import importlib
import os
import threading
from contextlib import suppress
from http.server import HTTPServer, BaseHTTPRequestHandler

from opus import (
    anon,
    app,
    config,
    db,
    logger,
    stop,
    thumb,
    userbot,
    yt,
)
from opus.helpers import botapi
from opus.plugins import all_modules


class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status":"ok","service":"CherryMusic"}')

    def log_message(self, format, *args):
        pass


def run_http_server():
    port = int(os.environ.get("PORT", 8000))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    logger.info(f"HTTP health check server started on port {port}")
    server.serve_forever()


async def idle():
    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGABRT):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop_event.set)
    await stop_event.wait()


async def main():
    http_thread = threading.Thread(target=run_http_server, daemon=True)
    http_thread.start()
    logger.info("HTTP server thread started for health checks")

    await db.connect()
    await app.boot()
    await userbot.boot()
    await anon.boot()
    await thumb.start()

    for module in all_modules:
        importlib.import_module(f"opus.plugins.{module}")
    logger.info(f"Loaded {len(all_modules)} modules.")

    yt.log_version()
    if config.COOKIES_URL:
        await yt.save_cookies(config.COOKIES_URL)

    sudoers = await db.get_sudoers()
    app.sudoers.update(sudoers)
    app.bl_users.update(await db.get_blacklisted())
    logger.info(f"Loaded {len(app.sudoers)} sudo users.")

    if config.BOT_SET_SETTINGS:
        await botapi.configure_bot_settings()

    if config.AUTO_RESUME:
        asyncio.create_task(anon.resume_saved_calls())

    await idle()
    await stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
