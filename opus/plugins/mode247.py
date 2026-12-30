# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


from pyrogram import filters, types

from opus import app, db, lang
from opus.helpers import botapi, can_manage_vc


@app.on_message(filters.command(["247", "stay"]) & filters.group & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _mode_247(_, m: types.Message):
    chat_id = m.chat.id
    if len(m.command) < 2:
        state = await db.is_247(chat_id)
        status = m.lang["autoplay_on"] if state else m.lang["autoplay_off"]
        return await botapi.send_ephemeral(m, m.lang["mode247_status"].format(status))

    sub = m.command[1].lower()
    if sub in ("on", "enable", "1", "true"):
        await db.set_247(chat_id, True)
        return await m.reply_text(m.lang["mode247_on"])
    if sub in ("off", "disable", "0", "false"):
        await db.set_247(chat_id, False)
        return await m.reply_text(m.lang["mode247_off"])

    await botapi.send_ephemeral(m, m.lang["mode247_usage"])
