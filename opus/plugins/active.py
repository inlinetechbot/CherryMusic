# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


import html
import os

from pyrogram import filters, types

from opus import app, db, lang, queue
from opus.helpers import rich


@app.on_message(filters.command(["ac", "activevc"]) & app.sudoers)
@lang.language()
async def _activevc(_, m: types.Message):
    if not db.active_calls:
        return await m.reply_text(m.lang["vc_empty"])

    if m.command[0] == "ac":
        return await m.reply_text(m.lang["vc_count"].format(len(db.active_calls)))

    sent = await m.reply_text(m.lang["vc_fetching"])
    rows = []
    text = ""

    for i, chat in enumerate(db.active_calls, start=1):
        playing = queue.get_current(chat)
        title = (playing.title if playing and playing.title else "Unknown")[:25]
        dur = playing.duration if playing else "00:00"
        rows.append([str(i), str(chat), title, str(dur)])
        text += f"\n{i}. <code>{chat}</code>\n    ➜ {html.escape(title)}"

    if len(rows) <= 20:
        sent_tbl = await rich.send_table_card(
            m.chat.id,
            f"Active Voice Chats ({len(rows)})",
            ["#", "Chat ID", "Track", "Duration"],
            rows,
        )
        if sent_tbl:
            try:
                await sent.delete()
            except Exception:
                pass
            return

    if len(text) < 4000:
        return await sent.edit_text(m.lang["vc_list"] + text)

    with open("activevc.txt", "w", encoding="utf-8") as f:
        f.write(text)
    await sent.edit_media(
        media=types.InputMediaDocument(
            media="activevc.txt",
            caption=m.lang["vc_list"],
        )
    )
    os.remove("activevc.txt")
