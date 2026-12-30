# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


import html
import math

from pyrogram import filters, types

from opus import anon, app, config, db, lang, queue, thumb
from opus.helpers import Track, botapi, buttons, can_manage_vc, rich

PAGE_SIZE = 10


def _build_queue_page(chat_id: int, _lang: dict, page: int = 1):
    items = queue.get_queue(chat_id)
    if not items:
        return None, None, 1, 1
    current = items[0]
    waiting = items[1:]
    total_pages = max(1, math.ceil(len(waiting) / PAGE_SIZE))
    page = max(1, min(page, total_pages))

    text = _lang["queue_curr"].format(
        current.url,
        html.escape((current.title or "Unknown")[:50]),
        current.duration,
        current.user,
    )
    if waiting:
        start = (page - 1) * PAGE_SIZE
        chunk = waiting[start : start + PAGE_SIZE]
        text += "<blockquote expandable>"
        for offset, media in enumerate(chunk, start=start + 1):
            text += _lang["queue_item"].format(
                offset,
                html.escape((media.title or "Unknown")[:45]),
                media.duration,
            )
        text += "</blockquote>"
    return current, text, page, total_pages


@app.on_message(filters.command(["queue", "playing"]) & filters.group & ~app.bl_users)
@lang.language()
async def _queue_func(_, m: types.Message):
    if not await db.get_call(m.chat.id):
        return await botapi.send_ephemeral(m, m.lang["not_playing"])

    _reply = await m.reply_text(m.lang["queue_fetching"])
    _media, _text, page, total_pages = _build_queue_page(m.chat.id, m.lang, 1)
    if not _media:
        return await _reply.edit_text(m.lang["not_playing"])

    _thumb = (
        await thumb.generate(_media)
        if isinstance(_media, Track)
        else config.DEFAULT_THUMB
    ) if config.THUMB_GEN else None

    _playing = await db.playing(m.chat.id)
    _buttons = buttons.queue_markup(
        m.chat.id,
        m.lang["playing"] if _playing else m.lang["paused"],
        _playing,
        page=page,
        total_pages=total_pages,
    )

    # Bot API 10.1+ Rich Table view when supported
    items = queue.get_queue(m.chat.id)
    if len(items) > 1:
        rows = [
            [
                "▶" if i == 0 else str(i),
                (it.title or "Unknown")[:32],
                str(it.duration),
            ]
            for i, it in enumerate(items[:11])
        ]
        sent_tbl = await rich.send_table_card(
            m.chat.id,
            "Playback Queue",
            ["#", "Track", "Duration"],
            rows,
            markup=_buttons,
            photo=_thumb,
        )
        if sent_tbl:
            try:
                await _reply.delete()
            except Exception:
                pass
            return

    if _thumb:
        await _reply.edit_media(
            media=types.InputMediaPhoto(
                media=_thumb,
                caption=_text,
            ),
            reply_markup=_buttons,
        )
    else:
        await _reply.edit_text(
            text=_text,
            reply_markup=_buttons,
        )


@app.on_callback_query(filters.regex(r"^qpage (-?\d+) (\d+)$") & ~app.bl_users)
@lang.language()
async def _queue_page_cb(_, query: types.CallbackQuery):
    chat_id = int(query.matches[0].group(1))
    page = int(query.matches[0].group(2))
    if not await db.get_call(chat_id):
        return await query.answer(query.lang["not_playing"], show_alert=True)

    _media, _text, page, total_pages = _build_queue_page(chat_id, query.lang, page)
    if not _media:
        return await query.answer(query.lang["not_playing"], show_alert=True)

    _playing = await db.playing(chat_id)
    mk = buttons.queue_markup(
        chat_id,
        query.lang["playing"] if _playing else query.lang["paused"],
        _playing,
        page=page,
        total_pages=total_pages,
    )
    try:
        if query.message.photo:
            await query.edit_message_caption(caption=_text, reply_markup=mk)
        else:
            await query.edit_message_text(text=_text, reply_markup=mk)
    except Exception:
        pass
    await query.answer()


@app.on_message(filters.command(["shuffle"]) & filters.group & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _shuffle_cmd(_, m: types.Message):
    if not await db.get_call(m.chat.id):
        return await botapi.send_ephemeral(m, m.lang["not_playing"])
    count = queue.shuffle(m.chat.id)
    if not count:
        return await botapi.send_ephemeral(m, m.lang["queue_shuffle_empty"])
    await m.reply_text(m.lang["queue_shuffled"].format(count, m.from_user.mention))


@app.on_message(filters.command(["remove", "rm"]) & filters.group & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _remove_cmd(_, m: types.Message):
    if not await db.get_call(m.chat.id):
        return await botapi.send_ephemeral(m, m.lang["not_playing"])
    if len(m.command) < 2 or not m.command[1].isdigit():
        return await botapi.send_ephemeral(m, m.lang["queue_remove_usage"])
    pos = int(m.command[1])
    removed = queue.remove_at(m.chat.id, pos)
    if not removed:
        return await botapi.send_ephemeral(m, m.lang["queue_invalid_pos"])
    await m.reply_text(
        m.lang["queue_removed"].format(
            html.escape(removed.title or "Unknown"), m.from_user.mention
        )
    )


@app.on_message(filters.command(["move", "mv"]) & filters.group & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _move_cmd(_, m: types.Message):
    if not await db.get_call(m.chat.id):
        return await botapi.send_ephemeral(m, m.lang["not_playing"])
    if len(m.command) < 3 or not (m.command[1].isdigit() and m.command[2].isdigit()):
        return await botapi.send_ephemeral(m, m.lang["queue_move_usage"])
    src, dst = int(m.command[1]), int(m.command[2])
    moved = queue.move(m.chat.id, src, dst)
    if not moved:
        return await botapi.send_ephemeral(m, m.lang["queue_invalid_pos"])
    await m.reply_text(
        m.lang["queue_moved"].format(
            html.escape(moved.title or "Unknown"), dst, m.from_user.mention
        )
    )


@app.on_message(filters.command(["jump", "skipto"]) & filters.group & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _jump_cmd(_, m: types.Message):
    if not await db.get_call(m.chat.id):
        return await botapi.send_ephemeral(m, m.lang["not_playing"])
    if len(m.command) < 2 or not m.command[1].isdigit():
        return await botapi.send_ephemeral(m, m.lang["queue_jump_usage"])
    pos = int(m.command[1])
    target = queue.jump(m.chat.id, pos)
    if not target:
        return await botapi.send_ephemeral(m, m.lang["queue_invalid_pos"])
    sent = await m.reply_text(m.lang["play_next"])
    if not target.file_path:
        from opus import yt

        target.file_path = await yt.download(
            target.id, video=target.video, title=target.title
        )
    target.message_id = sent.id
    await anon.play_media(m.chat.id, sent, target)


@app.on_message(filters.command(["clear", "clearqueue"]) & filters.group & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _clear_queue_cmd(_, m: types.Message):
    if not await db.get_call(m.chat.id):
        return await botapi.send_ephemeral(m, m.lang["not_playing"])
    cleared = queue.clear_waiting(m.chat.id)
    await m.reply_text(m.lang["queue_cleared"].format(cleared, m.from_user.mention))


@app.on_message(filters.command(["prev", "previous", "back"]) & filters.group & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _prev_cmd(_, m: types.Message):
    if not await db.get_call(m.chat.id):
        return await botapi.send_ephemeral(m, m.lang["not_playing"])
    sent = await m.reply_text(m.lang["play_next"])
    ok = await anon.play_previous(m.chat.id, sent)
    if not ok:
        return await sent.edit_text(m.lang["queue_no_prev"])
