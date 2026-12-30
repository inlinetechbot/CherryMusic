# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


import html
import re

import aiohttp
from pyrogram import enums, filters, types

from opus import app, db, lang, logger, queue
from opus.helpers import botapi


_CLEAN_RE = re.compile(
    r"\(.*?\)|\[.*?\]|official|video|audio|lyrics?|lyrical|full song|hd|4k|remix",
    re.IGNORECASE,
)


def _clean_song_query(raw: str) -> str:
    return re.sub(r"\s+", " ", _CLEAN_RE.sub(" ", raw or "")).strip()


async def _fetch_lyrics(query: str) -> tuple[str, str] | None:
    """Fetch (title_line, lyrics_text) from lrclib.net, falling back to lyrics.ovh."""
    cleaned = _clean_song_query(query) or query
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://lrclib.net/api/search",
                params={"q": cleaned},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    if isinstance(data, list):
                        for item in data:
                            text = (item.get("plainLyrics") or "").strip()
                            if not text and item.get("syncedLyrics"):
                                text = re.sub(
                                    r"\[\d+:\d+(?:\.\d+)?\]\s*", "", item["syncedLyrics"]
                                ).strip()
                            if text:
                                track = item.get("trackName") or cleaned
                                artist = item.get("artistName") or ""
                                heading = f"{track} — {artist}".strip(" —")
                                return heading, text
    except Exception as e:
        logger.debug(f"[Lyrics] lrclib error: {e}")

    # Fallback: lyrics.ovh when "Artist - Title" format is available
    if " - " in cleaned:
        artist, title = [p.strip() for p in cleaned.split(" - ", 1)]
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"https://api.lyrics.ovh/v1/{artist}/{title}",
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json(content_type=None)
                        text = (data.get("lyrics") or "").strip()
                        if text:
                            return f"{title} — {artist}", text
        except Exception as e:
            logger.debug(f"[Lyrics] lyrics.ovh error: {e}")

    return None


@app.on_message(filters.command(["lyrics", "lyric"]) & ~app.bl_users)
@lang.language()
async def _lyrics_cmd(_, m: types.Message):
    if len(m.command) >= 2:
        query = " ".join(m.command[1:]).strip()
    elif m.chat.type != enums.ChatType.PRIVATE and await db.get_call(m.chat.id):
        cur = queue.get_current(m.chat.id)
        if not cur:
            return await botapi.send_ephemeral(m, m.lang["lyrics_usage"])
        artist = getattr(cur, "channel_name", None) or ""
        query = f"{cur.title} {artist}".strip()
    else:
        return await botapi.send_ephemeral(m, m.lang["lyrics_usage"])

    sent = await m.reply_text(m.lang["lyrics_searching"].format(html.escape(query)))
    res = await _fetch_lyrics(query)
    if not res:
        return await sent.edit_text(m.lang["lyrics_not_found"].format(html.escape(query)))

    heading, text = res
    header = f"📜 <b>{html.escape(heading)}</b>\n\n"
    body = html.escape(text)
    if len(header) + len(body) > 3950:
        body = body[: 3900 - len(header)] + "\n..."

    full = f"{header}<blockquote expandable>{body}</blockquote>"
    await sent.edit_text(
        full,
        reply_markup=types.InlineKeyboardMarkup(
            [
                [
                    botapi.make_button(
                        text=m.lang["close"],
                        callback_data="lyrics close",
                        style=enums.ButtonStyle.DANGER,
                    )
                ]
            ]
        ),
    )


@app.on_callback_query(filters.regex(r"^lyrics close$") & ~app.bl_users)
async def _lyrics_close(_, query: types.CallbackQuery):
    try:
        await query.message.delete()
    except Exception:
        pass
    await query.answer()
