# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


from pyrogram import filters, types

from opus import anon, app, db, lang, queue
from opus.core.calls import FILTER_PRESETS
from opus.helpers import botapi, buttons, can_manage_vc


@app.on_message(
    filters.command(["filter", "filters", "resetfilter"]) & filters.group & ~app.bl_users
)
@lang.language()
@can_manage_vc
async def _filter_cmd(_, m: types.Message):
    chat_id = m.chat.id
    if not await db.get_call(chat_id):
        return await botapi.send_ephemeral(m, m.lang["not_playing"])

    current = await db.get_filter(chat_id)
    if m.command[0] == "resetfilter":
        preset = "none"
    elif len(m.command) < 2:
        return await m.reply_text(
            m.lang["filter_menu"].format(current),
            reply_markup=buttons.filter_markup(chat_id, current),
        )
    else:
        preset = m.command[1].lower()
        if preset in ("off", "normal", "clear", "reset"):
            preset = "none"
        if preset not in FILTER_PRESETS:
            return await botapi.send_ephemeral(
                m,
                m.lang["filter_invalid"].format(", ".join(FILTER_PRESETS.keys())),
            )

    sent = await m.reply_text(m.lang["filter_applying"].format(preset))
    ok = await anon.apply_filter(chat_id, sent, preset)
    if not ok:
        return await sent.edit_text(m.lang["not_playing"])
    await sent.edit_text(m.lang["filter_applied"].format(preset, m.from_user.mention))


@app.on_message(
    filters.command(["bass", "nightcore", "8d", "slowed", "treble", "karaoke", "soft"])
    & filters.group
    & ~app.bl_users
)
@lang.language()
@can_manage_vc
async def _quick_filter(_, m: types.Message):
    chat_id = m.chat.id
    if not await db.get_call(chat_id):
        return await botapi.send_ephemeral(m, m.lang["not_playing"])

    preset = m.command[0].lower()
    current = await db.get_filter(chat_id)
    target = "none" if current == preset else preset
    sent = await m.reply_text(m.lang["filter_applying"].format(target))
    ok = await anon.apply_filter(chat_id, sent, target)
    if ok:
        await sent.edit_text(m.lang["filter_applied"].format(target, m.from_user.mention))


@app.on_message(filters.command(["speed"]) & filters.group & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _speed_cmd(_, m: types.Message):
    chat_id = m.chat.id
    if not await db.get_call(chat_id):
        return await botapi.send_ephemeral(m, m.lang["not_playing"])
    if len(m.command) < 2:
        return await botapi.send_ephemeral(m, m.lang["speed_usage"])
    try:
        spd = float(m.command[1])
    except ValueError:
        return await botapi.send_ephemeral(m, m.lang["speed_usage"])
    if not (0.5 <= spd <= 2.0):
        return await botapi.send_ephemeral(m, m.lang["speed_range"])

    target = "none" if abs(spd - 1.0) < 0.01 else f"speed:{spd:.2f}"
    sent = await m.reply_text(m.lang["filter_applying"].format(target))
    ok = await anon.apply_filter(chat_id, sent, target)
    if ok:
        await sent.edit_text(m.lang["filter_applied"].format(target, m.from_user.mention))


@app.on_callback_query(filters.regex(r"^filter (open|set) (-?\d+)(?: (\S+))?$") & ~app.bl_users)
@lang.language()
@can_manage_vc
async def _filter_cb(_, query: types.CallbackQuery):
    action = query.matches[0].group(1)
    chat_id = int(query.matches[0].group(2))
    preset = query.matches[0].group(3)

    if not await db.get_call(chat_id):
        return await query.answer(query.lang["not_playing"], show_alert=True)

    current = await db.get_filter(chat_id)
    if action == "open":
        await query.answer()
        return await query.message.reply_text(
            query.lang["filter_menu"].format(current),
            reply_markup=buttons.filter_markup(chat_id, current),
        )

    if preset not in FILTER_PRESETS:
        return await query.answer("Invalid filter", show_alert=True)

    await query.answer(f"Applying {preset}...")
    ok = await anon.apply_filter(chat_id, query.message, preset)
    if ok:
        try:
            await query.edit_message_text(
                query.lang["filter_applied"].format(preset, query.from_user.mention),
                reply_markup=buttons.filter_markup(chat_id, preset),
            )
        except Exception:
            pass
