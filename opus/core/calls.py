# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


import os
import asyncio

from ntgcalls import (
    ConnectionNotFound,
    TelegramServerError,
    RTMPStreamingUnsupported,
    ConnectionError,
)
from pyrogram.errors import (
    ChatSendMediaForbidden,
    ChatSendPhotosForbidden,
    MessageIdInvalid,
)
from pyrogram.types import InputMediaPhoto, Message
from pytgcalls import PyTgCalls, exceptions, types
from pytgcalls.pytgcalls_session import PyTgCallsSession

from opus import (
    app,
    config,
    db,
    lang,
    logger,
    queue,
    thumb,
    userbot,
    yt,
)
from opus.helpers import Media, Track, buttons, rich


FILTER_PRESETS: dict[str, str] = {
    "none": "",
    "bass": "bass=g=12:f=110:w=0.6",
    "nightcore": "asetrate=48000*1.25,aresample=48000,atempo=1.0",
    "8d": "apulsator=hz=0.125",
    "slowed": "asetrate=48000*0.85,aresample=48000,aecho=0.8:0.88:60:0.4",
    "treble": "treble=g=8:f=3000:w=0.5",
    "karaoke": "stereotools=mlev=0.015625",
    "soft": "lowpass=f=2400,volume=0.85",
}


def build_ffmpeg_params(seek_time: int = 0, filter_name: str = "none") -> str | None:
    """Build combined FFmpeg -ss and -af parameters for PyTgCalls MediaStream."""
    parts = []
    if seek_time and seek_time > 1:
        parts.append(f"-ss {int(seek_time)}")

    af = ""
    if filter_name and filter_name != "none":
        if filter_name.startswith("speed:"):
            try:
                spd = float(filter_name.split(":", 1)[1])
                spd = max(0.5, min(2.0, spd))
                af = f"atempo={spd:.2f}"
            except ValueError:
                af = ""
        else:
            af = FILTER_PRESETS.get(filter_name, "")

    if af:
        parts.append(f'-af "{af}"')

    return " ".join(parts) if parts else None


class TgCall(PyTgCalls):
    def __init__(self):
        self.clients = []
        self._skip_votes: dict[int, set[int]] = {}

    def clear_votes(self, chat_id: int) -> None:
        self._skip_votes.pop(chat_id, None)

    def add_vote(self, chat_id: int, user_id: int) -> int:
        voters = self._skip_votes.setdefault(chat_id, set())
        voters.add(user_id)
        return len(voters)

    async def pause(self, chat_id: int) -> bool:
        client = await db.get_assistant(chat_id)
        await db.playing(chat_id, paused=True)
        return await client.pause(chat_id)

    async def resume(self, chat_id: int) -> bool:
        client = await db.get_assistant(chat_id)
        await db.playing(chat_id, paused=False)
        return await client.resume(chat_id)

    async def stop(self, chat_id: int) -> None:
        try:
            client = await db.get_assistant(chat_id)
        except Exception:
            client = None

        for media in queue.get_queue(chat_id):
            if media.file_path:
                asyncio.create_task(self._schedule_cleanup(media.file_path))

        queue.clear(chat_id)
        self.clear_votes(chat_id)
        rich.clear(chat_id)
        await db.remove_call(chat_id)
        await db.set_loop(chat_id, 0)
        await db.clear_vc_state(chat_id)

        if client:
            try:
                await client.leave_call(chat_id, close=False)
            except Exception:
                pass

    async def _persist_state(self, chat_id: int) -> None:
        if not config.AUTO_RESUME:
            return
        try:
            items = queue.get_queue(chat_id)
            if not items:
                await db.clear_vc_state(chat_id)
                return
            serialized = []
            for it in items[:20]:
                if isinstance(it, Track) or getattr(it, "id", None):
                    serialized.append(
                        {
                            "id": it.id,
                            "title": it.title or "Unknown",
                            "url": it.url or "",
                            "duration": it.duration or "00:00",
                            "duration_sec": it.duration_sec,
                            "video": bool(it.video),
                            "user": it.user or app.name,
                            "thumbnail": getattr(it, "thumbnail", "") or "",
                            "channel_name": getattr(it, "channel_name", "") or "",
                            "time": getattr(it, "time", 0) or 0,
                        }
                    )
            if serialized:
                await db.save_vc_state(chat_id, {"tracks": serialized})
        except Exception as e:
            logger.warning(f"[AutoResume] persist error in {chat_id}: {e}")

    async def play_media(
        self,
        chat_id: int,
        message: Message,
        media: Media | Track,
        seek_time: int = 0,
        silent_ui: bool = False,
    ) -> None:
        client = await db.get_assistant(chat_id)
        _lang = await lang.get_lang(chat_id)
        _thumb = (
            await thumb.generate(media)
            if isinstance(media, Track)
            else config.DEFAULT_THUMB
        ) if config.THUMB_GEN else None

        if not media.file_path:
            await message.edit_text(_lang["error_no_file"].format(config.SUPPORT_CHAT))
            return await self.play_next(chat_id)

        active_filter = await db.get_filter(chat_id)
        ffmpeg_params = build_ffmpeg_params(seek_time, active_filter)

        stream = types.MediaStream(
            media_path=media.file_path,
            audio_parameters=types.AudioQuality.HIGH,
            video_parameters=types.VideoQuality.HD_720p,
            audio_flags=types.MediaStream.Flags.REQUIRED,
            video_flags=(
                types.MediaStream.Flags.AUTO_DETECT
                if media.video
                else types.MediaStream.Flags.IGNORE
            ),
            ffmpeg_parameters=ffmpeg_params,
        )
        try:
            await client.play(
                chat_id=chat_id,
                stream=stream,
                config=types.GroupCallConfig(auto_start=False),
            )
            if not seek_time and not silent_ui:
                media.time = 1
                self.clear_votes(chat_id)
                await db.add_call(chat_id)
                asyncio.create_task(self._preload_next(chat_id))
                asyncio.create_task(self._persist_state(chat_id))

                text = _lang["play_media"].format(
                    media.url,
                    media.title,
                    media.duration,
                    media.user,
                )
                if active_filter and active_filter != "none":
                    text += f"\n<blockquote>🎛 <b>Filter:</b> <code>{active_filter}</code></blockquote>"

                sent_rich = await rich.send_player(
                    chat_id, message, _thumb, text, _lang, duration=media.duration_sec
                )
                if sent_rich:
                    media.message_id = sent_rich.id
                    return

                from opus.plugins.autoplay import is_autoplay as _is_autoplay

                _ap_on = await _is_autoplay(chat_id)
                _ap_text = "ᴀᴜᴛᴏᴘʟᴀʏ: ᴏɴ ✅" if _ap_on else "ᴀᴜᴛᴏᴘʟᴀʏ: ᴏꜰꜰ ❌"
                has_next = queue.get_next(chat_id, check=True) is not None
                keyboard = buttons.controls(
                    chat_id,
                    autoplay_on=_ap_on,
                    autoplay_text=_ap_text,
                    has_next=has_next,
                )
                try:
                    if _thumb:
                        await message.edit_media(
                            media=InputMediaPhoto(
                                media=_thumb,
                                caption=text,
                            ),
                            reply_markup=keyboard,
                        )
                    else:
                        await message.edit_text(text, reply_markup=keyboard)
                except (ChatSendMediaForbidden, ChatSendPhotosForbidden, MessageIdInvalid):
                    if _thumb:
                        sent = await app.send_photo(
                            chat_id=chat_id,
                            photo=_thumb,
                            caption=text,
                            reply_markup=keyboard,
                        )
                    else:
                        sent = await app.send_message(
                            chat_id=chat_id,
                            text=text,
                            reply_markup=keyboard,
                        )
                    media.message_id = sent.id
        except FileNotFoundError:
            await message.edit_text(_lang["error_no_file"].format(config.SUPPORT_CHAT))
            await self.play_next(chat_id)
        except exceptions.NoActiveGroupCall:
            await self.stop(chat_id)
            await message.edit_text(_lang["error_no_call"])
        except exceptions.NoAudioSourceFound:
            await message.edit_text(_lang["error_no_audio"])
            await self.play_next(chat_id)
        except (ConnectionError, ConnectionNotFound, TelegramServerError):
            await self.stop(chat_id)
            await message.edit_text(_lang["error_tg_server"])
        except RTMPStreamingUnsupported:
            await self.stop(chat_id)
            await message.edit_text(_lang["error_rtmp"])

    async def apply_filter(self, chat_id: int, message: Message, filter_name: str) -> bool:
        """Apply an FFmpeg audio filter live by re-seeking the current track."""
        media = queue.get_current(chat_id)
        if not media or not media.file_path:
            return False
        await db.set_filter(chat_id, filter_name)
        seek_pos = max(1, int(getattr(media, "time", 1) or 1))
        await self.play_media(chat_id, message, media, seek_time=seek_pos, silent_ui=True)
        await rich.update(
            chat_id,
            note=f"🎛 <b>Audio Filter:</b> <code>{filter_name}</code>",
            force=True,
        )
        return True

    async def replay(self, chat_id: int) -> None:
        if not await db.get_call(chat_id):
            return

        media = queue.get_current(chat_id)
        if not media:
            return
        _lang = await lang.get_lang(chat_id)
        msg = await app.send_message(chat_id=chat_id, text=_lang["play_again"])
        media.message_id = msg.id
        await self.play_media(chat_id, msg, media)

    async def play_previous(self, chat_id: int, message: Message) -> bool:
        prev = queue.pop_history(chat_id)
        if not prev:
            return False
        cur = queue.get_current(chat_id)
        if cur:
            # Push current back so user can skip forward to it again
            queue.queues[chat_id].appendleft(prev)
        else:
            queue.add(chat_id, prev)

        if not prev.file_path:
            prev.file_path = await yt.download(prev.id, video=prev.video, title=prev.title)
        if not prev.file_path:
            return False
        prev.message_id = message.id
        await self.play_media(chat_id, message, prev)
        return True

    async def play_next(self, chat_id: int) -> None:
        if loop := await db.get_loop(chat_id):
            await db.set_loop(chat_id, loop - 1)
            return await self.replay(chat_id)

        finished = queue.get_current(chat_id)
        if finished and getattr(finished, "time", 0) > 0:
            queue.push_history(chat_id, finished)

        media = queue.get_next(chat_id)
        if not media:
            return await self.stop(chat_id)

        try:
            if media.message_id:
                await app.delete_messages(
                    chat_id=chat_id,
                    message_ids=media.message_id,
                    revoke=True,
                )
                media.message_id = 0
        except Exception:
            pass

        _lang = await lang.get_lang(chat_id)
        msg = await app.send_message(chat_id=chat_id, text=_lang["play_next"])
        if not media.file_path:
            media.file_path = await yt.download(media.id, video=media.video, title=media.title)
            if not media.file_path:
                await msg.edit_text(_lang["error_no_file"].format(config.SUPPORT_CHAT))
                return await self.play_next(chat_id)

        media.message_id = msg.id
        await self.play_media(chat_id, msg, media)

    async def _preload_next(self, chat_id: int) -> None:
        """Download the next queued track in the background to eliminate gaps."""
        try:
            q = queue.get_queue(chat_id)
            if len(q) < 2:
                return
            nxt = q[1]
            if nxt.file_path:
                return
            path = await yt.download(nxt.id, video=nxt.video, title=nxt.title)
            if not path:
                return
            if nxt in queue.get_queue(chat_id):
                nxt.file_path = path
            else:
                asyncio.create_task(self._schedule_cleanup(path))
        except Exception as e:
            logger.warning(f"[Preload] fail: {e}")

    async def resume_saved_calls(self) -> None:
        """Restore active group voice chats persisted before a bot restart."""
        await asyncio.sleep(3)
        states = await db.get_vc_states()
        if not states:
            return
        logger.info(f"[AutoResume] Found {len(states)} saved VC session(s) to restore.")
        for doc in states:
            chat_id = doc["_id"]
            tracks = doc.get("tracks") or []
            if not tracks:
                await db.clear_vc_state(chat_id)
                continue
            try:
                queue.clear(chat_id)
                for td in tracks:
                    queue.add(
                        chat_id,
                        Track(
                            id=td["id"],
                            title=td.get("title", "Unknown"),
                            url=td.get("url", ""),
                            duration=td.get("duration", "00:00"),
                            duration_sec=td.get("duration_sec", 0),
                            video=bool(td.get("video", False)),
                            user=td.get("user", app.name),
                            thumbnail=td.get("thumbnail", ""),
                            channel_name=td.get("channel_name", ""),
                        ),
                    )
                first = queue.get_current(chat_id)
                if not first:
                    continue
                first.file_path = await yt.download(
                    first.id, video=first.video, title=first.title
                )
                if not first.file_path:
                    await db.clear_vc_state(chat_id)
                    continue
                _lang = await lang.get_lang(chat_id)
                msg = await app.send_message(
                    chat_id,
                    _lang.get("auto_resume", "🔄 <b>Bot restarted — resuming playback...</b>"),
                )
                first.message_id = msg.id
                resume_sec = max(0, int(tracks[0].get("time", 0) or 0))
                await self.play_media(chat_id, msg, first, seek_time=resume_sec)
            except Exception as e:
                logger.warning(f"[AutoResume] Failed in {chat_id}: {e}")
                await db.clear_vc_state(chat_id)

    async def ping(self) -> float:
        if not self.clients:
            return 0.0
        pings = [client.ping for client in self.clients]
        return round(sum(pings) / len(pings), 2)

    async def decorators(self, client: PyTgCalls) -> None:
        @client.on_update()
        async def update_handler(_, update: types.Update) -> None:
            if isinstance(update, types.StreamEnded):
                if update.stream_type == types.StreamEnded.Type.AUDIO:
                    finished = queue.get_current(update.chat_id)
                    is_looping = bool(await db.get_loop(update.chat_id))

                    await self.play_next(update.chat_id)

                    if finished and not is_looping:
                        asyncio.create_task(
                            self._schedule_cleanup(finished.file_path)
                        )
            elif isinstance(update, types.ChatUpdate):
                if update.status in [
                    types.ChatUpdate.Status.KICKED,
                    types.ChatUpdate.Status.LEFT_GROUP,
                    types.ChatUpdate.Status.CLOSED_VOICE_CHAT,
                ]:
                    await self.stop(update.chat_id)

    async def _schedule_cleanup(self, file_path: str, delay: int = 1800) -> None:
        if not file_path:
            return

        await asyncio.sleep(delay)

        try:
            real = os.path.realpath(file_path)
            downloads_dir = os.path.realpath("downloads")
            if not real.startswith(downloads_dir + os.sep):
                return
            if os.path.exists(real):
                os.remove(real)
                logger.info(f"[Cleanup] Deleted: {file_path}")
        except Exception as e:
            logger.warning(f"[Cleanup] Delete error for {file_path}: {e}")

    async def boot(self) -> None:
        PyTgCallsSession.notice_displayed = True
        for ub in userbot.clients:
            client = PyTgCalls(ub, cache_duration=100)
            await client.start()
            self.clients.append(client)
            await self.decorators(client)
        logger.info("PyTgCalls client(s) started.")
