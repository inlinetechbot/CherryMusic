# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


import asyncio
import os
import time

from pyrogram import types

from opus import config
from opus.helpers import Media, buttons, utils


class Telegram:
    def __init__(self):
        self.active = []
        self.events = {}
        self.last_edit = {}
        self.active_tasks = {}
        self.sleep = 5

    def get_media(self, msg: types.Message) -> bool:
        return any([msg.video, msg.audio, msg.document, msg.voice])

    async def cancel(self, query: types.CallbackQuery):
        event = self.events.get(query.message.id)
        task = self.active_tasks.pop(query.message.id, None)
        if event:
            event.set()

        if task and not task.done():
            task.cancel()
        if event or task:
            await query.edit_message_text(
                query.lang["dl_cancel"].format(query.from_user.mention)
            )
        else:
            await query.answer(query.lang["dl_not_found"], show_alert=True)

    async def download(self, msg: types.Message, sent: types.Message) -> Media | None:
        msg_id = sent.id
        event = asyncio.Event()
        self.events[msg_id] = event
        self.last_edit[msg_id] = 0
        start_time = time.time()

        media = msg.audio or msg.voice or msg.video or msg.document
        if not media:
            return None

        file_id = getattr(media, "file_unique_id", None) or str(msg.id)
        raw_name = getattr(media, "file_name", None) or ""
        mime_type = getattr(media, "mime_type", None) or ""

        if "." in raw_name:
            file_ext = raw_name.rsplit(".", 1)[-1].lower()
        elif msg.voice:
            file_ext = "ogg"
        elif mime_type.startswith("video/"):
            file_ext = "mp4"
        elif mime_type.startswith("audio/"):
            file_ext = mime_type.split("/", 1)[-1].split(";")[0] or "mp3"
        else:
            file_ext = "mp3"

        file_size = getattr(media, "file_size", 0) or 0
        file_title = (
            getattr(media, "title", None)
            or (raw_name.rsplit(".", 1)[0] if raw_name else None)
            or ("Voice Message" if msg.voice else "Telegram File")
        )
        duration = getattr(media, "duration", 0) or 0
        video = bool(msg.video or mime_type.startswith("video/"))

        if duration > config.DURATION_LIMIT:
            await sent.edit_text(
                sent.lang["play_duration_limit"].format(config.DURATION_LIMIT // 60)
            )
            return await sent.stop_propagation()

        if file_size > 200 * 1024 * 1024:
            await sent.edit_text(sent.lang["dl_limit"])
            return await sent.stop_propagation()

        async def progress(current, total):
            if event.is_set() or not total:
                return

            now = time.time()
            if now - self.last_edit[msg_id] < self.sleep:
                return

            self.last_edit[msg_id] = now
            percent = current * 100 / total
            speed = current / max(now - start_time, 1e-6)
            eta = utils.format_eta(int((total - current) / max(speed, 1)))
            text = sent.lang["dl_progress"].format(
                utils.format_size(current),
                utils.format_size(total),
                percent,
                utils.format_size(speed),
                eta,
            )

            try:
                await sent.edit_text(
                    text, reply_markup=buttons.cancel_dl(sent.lang["cancel"])
                )
            except Exception:
                pass

        file_path = f"downloads/{file_id}.{file_ext}"
        try:
            if not os.path.exists(file_path):
                if file_id in self.active:
                    await sent.edit_text(sent.lang["dl_active"])
                    return await sent.stop_propagation()

                self.active.append(file_id)
                task = asyncio.create_task(
                    msg.download(file_name=file_path, progress=progress)
                )
                self.active_tasks[msg_id] = task
                await task
                if file_id in self.active:
                    self.active.remove(file_id)
                self.active_tasks.pop(msg_id, None)
                await sent.edit_text(
                    sent.lang["dl_complete"].format(round(time.time() - start_time, 2))
                )

            return Media(
                id=file_id,
                duration=time.strftime("%M:%S", time.gmtime(duration)),
                duration_sec=duration,
                file_path=file_path,
                message_id=sent.id,
                url=msg.link,
                title=file_title[:25],
                video=video,
            )
        except asyncio.CancelledError:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except OSError:
                pass
            return await sent.stop_propagation()
        finally:
            self.events.pop(msg_id, None)
            self.last_edit.pop(msg_id, None)
            self.active_tasks.pop(msg_id, None)
            if file_id in self.active:
                self.active.remove(file_id)

    async def process_m3u8(self, url: str, msg_id: int, video: bool) -> Media:
        return Media(
            id=str(msg_id),
            file_path=url,
            message_id=msg_id,
            url=url,
            title="M3U8 Stream",
            video=video,
        )
