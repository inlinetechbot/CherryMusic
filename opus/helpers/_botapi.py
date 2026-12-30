# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic

"""
Telegram Bot API 9.x - 10.5 capability layer with safe runtime fallbacks.

Features supported (auto-enabled when the installed Kurigram/Pyrogram fork exposes them):
- Bot API 9.x:  Private-chat Forum Topics (`has_topics_enabled`, `create_forum_topic`)
                and `send_message_draft` streaming updates.
- Bot API 10.1: Rich Messages & Tables (`InputRichBlockTable` / `RichTableCell`).
- Bot API 10.2: Ephemeral group messages (`is_ephemeral` / `send_ephemeral_message`).
- Bot API 10.3+: Disabled button states (`disabled=True` / `DisabledButton`).
- Bot API 10.5: `set_my_settings` startup configuration.
"""

import asyncio
import inspect
from typing import Iterable

from pyrogram import enums, types

from opus import app, config, db, logger


def _supports_kw(fn, kw: str) -> bool:
    try:
        return kw in inspect.signature(fn).parameters
    except Exception:
        return False


def make_button(
    text: str,
    callback_data: str | None = None,
    url: str | None = None,
    style=None,
    copy_text: str | None = None,
    disabled: bool = False,
) -> types.InlineKeyboardButton:
    """Create an InlineKeyboardButton with optional Bot API 10.3+ disabled state."""
    kw: dict = {"text": text}
    if url:
        kw["url"] = url
    elif copy_text:
        kw["copy_text"] = copy_text
    elif callback_data:
        kw["callback_data"] = callback_data

    if style is not None and _supports_kw(types.InlineKeyboardButton.__init__, "style"):
        kw["style"] = style

    if disabled:
        disabled_cls = getattr(types, "DisabledButton", None)
        if disabled_cls is not None:
            try:
                return disabled_cls(text=text)
            except Exception:
                pass
        if _supports_kw(types.InlineKeyboardButton.__init__, "disabled"):
            kw["disabled"] = True

    return types.InlineKeyboardButton(**kw)


async def send_ephemeral(
    message: types.Message,
    text: str,
    reply_markup=None,
    auto_delete_sec: int = 15,
):
    """
    Send an ephemeral message (Bot API 10.2+) visible only to the caller when
    supported, otherwise fall back to a regular reply (auto-deleted after
    `auto_delete_sec` in groups when `EPHEMERAL_MODE` is on).
    """
    chat_id = message.chat.id
    user_id = getattr(getattr(message, "from_user", None), "id", None)

    if config.EPHEMERAL_MODE and chat_id < 0:
        if hasattr(app, "send_ephemeral_message"):
            try:
                return await app.send_ephemeral_message(
                    chat_id=chat_id,
                    user_id=user_id,
                    text=text,
                    reply_markup=reply_markup,
                )
            except Exception:
                pass

        if _supports_kw(app.send_message, "is_ephemeral"):
            try:
                return await app.send_message(
                    chat_id=chat_id,
                    text=text,
                    reply_markup=reply_markup,
                    is_ephemeral=True,
                )
            except Exception:
                pass

    sent = await message.reply_text(text=text, reply_markup=reply_markup)
    if config.EPHEMERAL_MODE and chat_id < 0 and auto_delete_sec > 0 and sent:
        async def _cleanup():
            await asyncio.sleep(auto_delete_sec)
            try:
                await sent.delete()
            except Exception:
                pass

        asyncio.create_task(_cleanup())
    return sent


async def stream_draft(
    chat_id: int,
    chunks: Iterable[str],
    reply_to_message_id: int | None = None,
    delay: float = 0.25,
) -> types.Message | None:
    """
    Stream progressive text using Bot API 9.x `send_message_draft` when available,
    falling back to normal `send_message` + `edit_text`.
    """
    buf = ""
    draft_fn = getattr(app, "send_message_draft", None)
    if draft_fn is not None:
        try:
            draft_id = abs(hash((chat_id, reply_to_message_id or 0))) % 2_000_000_000 or 1
            for chunk in chunks:
                buf += chunk
                await draft_fn(
                    chat_id=chat_id,
                    draft_id=draft_id,
                    text=buf[:4096],
                )
                await asyncio.sleep(delay)
            return await app.send_message(
                chat_id=chat_id,
                text=buf[:4096],
                reply_to_message_id=reply_to_message_id,
            )
        except Exception:
            buf = ""

    sent = None
    for chunk in chunks:
        buf += chunk
        if sent is None:
            sent = await app.send_message(
                chat_id=chat_id,
                text=buf[:4096],
                reply_to_message_id=reply_to_message_id,
            )
        else:
            try:
                await sent.edit_text(buf[:4096])
            except Exception:
                pass
        await asyncio.sleep(delay)
    return sent


async def get_or_create_dm_topic(user_id: int, topic_key: str, title: str) -> int | None:
    """
    Bot API 9.x: Create or retrieve a private-chat Forum Topic ID for a user
    when the user has topics enabled in DM (`has_topics_enabled`).
    """
    if not config.DM_TOPICS:
        return None

    existing = await db.get_topic(user_id, topic_key)
    if existing:
        return existing

    if not hasattr(app, "create_forum_topic"):
        return None

    try:
        user = await app.get_users(user_id)
        if not getattr(user, "has_topics_enabled", False):
            return None
        topic = await app.create_forum_topic(chat_id=user_id, title=title[:128])
        tid = getattr(topic, "id", None) or getattr(topic, "message_thread_id", None)
        if tid:
            await db.set_topic(user_id, topic_key, int(tid))
            return int(tid)
    except Exception:
        return None
    return None


async def send_dm_topic(
    user_id: int,
    topic_key: str,
    topic_title: str,
    text: str,
    reply_markup=None,
):
    """Send a DM routed into a dedicated Bot API 9.x private topic if enabled."""
    tid = await get_or_create_dm_topic(user_id, topic_key, topic_title)
    kw: dict = {"chat_id": user_id, "text": text, "reply_markup": reply_markup}
    if tid and _supports_kw(app.send_message, "message_thread_id"):
        kw["message_thread_id"] = tid
    try:
        return await app.send_message(**kw)
    except Exception:
        kw.pop("message_thread_id", None)
        return await app.send_message(**kw)


async def configure_bot_settings() -> None:
    """Bot API 10.5 `setMySettings`: sync bot capabilities on startup if exposed."""
    fn = getattr(app, "set_my_settings", None)
    if fn is None:
        logger.info("[BotAPI] set_my_settings not exposed by installed Kurigram; skipped.")
        return
    try:
        sig = inspect.signature(fn)
        kw = {}
        for k, v in (
            ("inline_mode_enabled", True),
            ("allows_groups", True),
            ("can_read_all_group_messages", True),
            ("has_topics_enabled", True),
        ):
            if k in sig.parameters:
                kw[k] = v
        await fn(**kw)
        logger.info("[BotAPI] set_my_settings synced successfully.")
    except Exception as e:
        logger.warning(f"[BotAPI] set_my_settings failed: {e}")


def build_rich_table(headers: list[str], rows: list[list[str]]):
    """
    Build a Bot API 10.1+ Rich Table block if supported by Kurigram, else None.
    """
    table_cls = getattr(types, "InputRichBlockTable", None)
    row_cls = getattr(types, "InputRichTableRow", None) or getattr(types, "RichTableRow", None)
    cell_cls = getattr(types, "InputRichTableCell", None) or getattr(types, "RichTableCell", None)
    if not (table_cls and row_cls and cell_cls):
        return None
    try:
        t_rows = [
            row_cls(
                cells=[
                    cell_cls(
                        blocks=[
                            types.InputRichBlockParagraph(
                                text=types.RichTextBold(text=str(h))
                            )
                        ]
                    )
                    for h in headers
                ]
            )
        ]
        for r in rows:
            t_rows.append(
                row_cls(
                    cells=[
                        cell_cls(blocks=[types.InputRichBlockParagraph(text=str(c))])
                        for c in r
                    ]
                )
            )
        return table_cls(rows=t_rows)
    except Exception:
        return None
