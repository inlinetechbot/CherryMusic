# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


import asyncio
import html

from pyrogram import filters, types

from opus import anon, app, config, db, lang, queue, tg, yt
from opus.core import resolver
from opus.helpers import buttons, rich, utils
from opus.helpers._play import checkUB


def playlist_to_queue(chat_id: int, tracks: list) -> str:
    text = "<blockquote expandable>"
    for track in tracks:
        pos = queue.add(chat_id, track)
        text += f"<b>{pos}.</b> {html.escape(track.title or 'Unknown')}\n"
    text = text[:1948] + "</blockquote>"
    return text


async def _resolve_external_playlist(queries: list[str], limit: int, mention: str, video: bool):
    tracks = []
    for q in queries[:limit]:
        t = await yt.search(q, 0, video=video)
        if t:
            t.user = mention
            tracks.append(t)
    return tracks


@app.on_message(
    filters.command(["play", "playforce", "vplay", "vplayforce"])
    & filters.group
    & ~app.bl_users
)
@lang.language()
@checkUB
async def play_hndlr(
    _,
    m: types.Message,
    force: bool = False,
    m3u8: bool = False,
    video: bool = False,
    url: str = None,
) -> None:
    try:
        await m.delete()
    except Exception:
        pass

    sent = await m.reply_text(m.lang["play_searching"])
    file = None
    mention = m.from_user.mention
    media = tg.get_media(m.reply_to_message) if m.reply_to_message else None
    tracks = []

    if media:
        setattr(sent, "lang", m.lang)
        file = await tg.download(m.reply_to_message, sent)

    elif m3u8:
        file = await tg.process_m3u8(url, sent.id, video)

    elif url:
        if resolver.is_external_music_url(url):
            await sent.edit_text(m.lang["playlist_fetch"])
            queries = await resolver.resolve_query(url)
            if len(queries) > 1:
                tracks = await _resolve_external_playlist(
                    queries, config.PLAYLIST_LIMIT, mention, video
                )
                if tracks:
                    file = tracks.pop(0)
                    file.message_id = sent.id
            elif queries:
                file = await yt.search(queries[0], sent.id, video=video)
        elif "playlist" in url:
            await sent.edit_text(m.lang["playlist_fetch"])
            tracks = await yt.playlist(
                config.PLAYLIST_LIMIT, mention, url, video
            )

            if not tracks:
                return await sent.edit_text(m.lang["playlist_error"])

            file = tracks[0]
            tracks.remove(file)
            file.message_id = sent.id
        else:
            file = await yt.search(url, sent.id, video=video)

        if not file:
            return await sent.edit_text(
                m.lang["play_not_found"].format(config.SUPPORT_CHAT)
            )

    elif len(m.command) >= 2:
        query = " ".join(m.command[1:])
        file = await yt.search(query, sent.id, video=video)
        if not file:
            return await sent.edit_text(
                m.lang["play_not_found"].format(config.SUPPORT_CHAT)
            )

    if not file:
        return await sent.edit_text(m.lang["play_usage"])

    if file.duration_sec > config.DURATION_LIMIT:
        return await sent.edit_text(
            m.lang["play_duration_limit"].format(config.DURATION_LIMIT // 60)
        )

    if await db.is_logger():
        await utils.play_log(m, sent.link, file.title, file.duration)

    file.user = mention
    if force:
        queue.force_add(m.chat.id, file)
    else:
        position = queue.add(m.chat.id, file)

        if position != 0 or await db.get_call(m.chat.id):
            if not await rich.send_queued(
                sent,
                m.chat.id,
                position,
                file,
                m.from_user.mention,
                m.lang,
                items=queue.get_queue(m.chat.id),
            ):
                await sent.edit_text(
                    m.lang["play_queued"].format(
                        position,
                        file.url,
                        html.escape(file.title or "Unknown"),
                        file.duration,
                        m.from_user.mention,
                    ),
                    reply_markup=buttons.play_queued(
                        m.chat.id, file.id, m.lang["play_now"]
                    ),
                )
            if tracks:
                added = playlist_to_queue(m.chat.id, tracks)
                await app.send_message(
                    chat_id=m.chat.id,
                    text=m.lang["playlist_queued"].format(len(tracks)) + added,
                )
            asyncio.create_task(anon._preload_next(m.chat.id))
            return

    if not file.file_path:
        file.file_path = yt.find_downloaded(file.id, video)
        if not file.file_path:
            await sent.edit_text(m.lang["play_downloading"])
            file.file_path = await yt.download(file.id, video=video, title=file.title)

    await anon.play_media(chat_id=m.chat.id, message=sent, media=file)
    if not tracks:
        return
    added = playlist_to_queue(m.chat.id, tracks)
    await app.send_message(
        chat_id=m.chat.id,
        text=m.lang["playlist_queued"].format(len(tracks)) + added,
    )
