# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


from pyrogram import filters, types

from opus import anon, app, config, db, lang
from opus.helpers import botapi, buttons


async def _handle_vote_skip(chat_id: int, user_id: int, user_mention: str, _lang: dict):
    if not await db.get_call(chat_id):
        return None, _lang["not_playing"]

    count = anon.add_vote(chat_id, user_id)
    required = config.VOTE_SKIP_COUNT
    if count >= required:
        anon.clear_votes(chat_id)
        await anon.play_next(chat_id)
        return True, _lang["vskip_passed"].format(count, required, user_mention)
    return False, _lang["vskip_progress"].format(count, required)


@app.on_message(filters.command(["vskip", "voteskip"]) & filters.group & ~app.bl_users)
@lang.language()
async def _vskip_cmd(_, m: types.Message):
    passed, text = await _handle_vote_skip(
        m.chat.id, m.from_user.id, m.from_user.mention, m.lang
    )
    if passed is None:
        return await botapi.send_ephemeral(m, text)
    if passed:
        return await m.reply_text(text)

    voters = len(anon._skip_votes.get(m.chat.id, set()))
    await m.reply_text(
        text,
        reply_markup=buttons.vote_skip_markup(
            m.chat.id, voters, config.VOTE_SKIP_COUNT
        ),
    )


@app.on_callback_query(filters.regex(r"^vskip (-?\d+)$") & ~app.bl_users)
@lang.language()
async def _vskip_cb(_, query: types.CallbackQuery):
    chat_id = int(query.matches[0].group(1))
    passed, text = await _handle_vote_skip(
        chat_id, query.from_user.id, query.from_user.mention, query.lang
    )
    if passed is None:
        return await query.answer(text, show_alert=True)
    if passed:
        await query.answer("Vote skip passed!", show_alert=True)
        try:
            return await query.edit_message_text(text)
        except Exception:
            return

    voters = len(anon._skip_votes.get(chat_id, set()))
    await query.answer(f"Voted ({voters}/{config.VOTE_SKIP_COUNT})")
    try:
        await query.edit_message_text(
            text,
            reply_markup=buttons.vote_skip_markup(
                chat_id, voters, config.VOTE_SKIP_COUNT
            ),
        )
    except Exception:
        pass
