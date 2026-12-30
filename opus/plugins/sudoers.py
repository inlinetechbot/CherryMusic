# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


from pyrogram import filters, types

from opus import app, db, lang
from opus.helpers import utils


@app.on_message(filters.command(["addsudo", "delsudo", "rmsudo"]) & filters.user(app.owner))
@lang.language()
async def _sudo(_, m: types.Message):
    user = await utils.extract_user(m)
    if not user:
        return await m.reply_text(m.lang["user_not_found"])

    if m.command[0] == "addsudo":
        if user.id in app.sudoers:
            return await m.reply_text(m.lang["sudo_already"].format(user.mention))

        app.sudoers.add(user.id)
        await db.add_sudo(user.id)
        await m.reply_text(m.lang["sudo_added"].format(user.mention))
    else:
        if user.id not in app.sudoers:
            return await m.reply_text(m.lang["sudo_not"].format(user.mention))

        app.sudoers.discard(user.id)
        await db.del_sudo(user.id)
        await m.reply_text(m.lang["sudo_removed"].format(user.mention))


@app.on_message(filters.command(["listsudo", "sudolist"]))
@lang.language()
async def _listsudo(_, m: types.Message):
    sent = await m.reply_text(m.lang["sudo_fetching"])

    owner_mentions = []
    for oid in app.owner:
        try:
            u = await app.get_users(oid)
            owner_mentions.append(u.mention)
        except Exception:
            owner_mentions.append(f"<code>{oid}</code>")

    txt = m.lang["sudo_owner"].format(", ".join(owner_mentions) or "None")
    sudoers = [uid for uid in await db.get_sudoers() if uid not in app.owner]
    if sudoers:
        txt += m.lang["sudo_users"]

    for user_id in sudoers:
        try:
            user = (await app.get_users(user_id)).mention
            txt += f"\n- {user}"
        except Exception:
            txt += f"\n- <code>{user_id}</code>"

    await sent.edit_text(txt)
