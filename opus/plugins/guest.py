# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic

"""Optional Bot API 10.0 Guest Mode handler (auto-active if Kurigram supports it)."""

import html

from opus import app, logger, yt
from opus.helpers import buttons


def _register_guest_handler() -> None:
    on_guest = getattr(app, "on_guest_message", None)
    if on_guest is None:
        return

    @on_guest()
    async def _guest_handler(_, message):
        text = (getattr(message, "text", None) or "").strip()
        if not text:
            return
        # Strip @botusername mention if present
        if app.username:
            text = text.replace(f"@{app.username}", "").strip()
        if not text:
            return
        try:
            track = await yt.search(text, 0, video=False)
            if not track:
                return await message.reply_text("No matching track found.")
            caption = (
                f"🎵 <b>{html.escape(track.title or 'Unknown')}</b>\n"
                f"⏱ <b>Duration:</b> {track.duration}\n"
                f"🔗 <a href='{track.url}'>Watch on YouTube</a>"
            )
            await message.reply_text(caption, reply_markup=buttons.yt_key(track.url))
        except Exception as e:
            logger.debug(f"[GuestMode] handler error: {e}")

    logger.info("[BotAPI] Bot API 10.0 Guest Mode handler enabled.")


_register_guest_handler()
