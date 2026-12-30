# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic

from pyrogram import types, enums

from opus import app, config, lang
from opus.core.lang import lang_codes
from opus.helpers._botapi import make_button


class Inline:
    def __init__(self):
        self.ikm = types.InlineKeyboardMarkup
        self.ikb = types.InlineKeyboardButton

    def cancel_dl(self, text) -> types.InlineKeyboardMarkup:
        return self.ikm(
            [[make_button(text=text, callback_data="cancel_dl", style=enums.ButtonStyle.DANGER)]]
        )

    def controls(
        self,
        chat_id: int,
        status: str = None,
        timer: str = None,
        remove: bool = False,
        autoplay_on: bool = False,
        autoplay_text: str = "ᴀᴜᴛᴏᴘʟᴀʏ: ᴏꜰꜰ ❌",
        has_next: bool = True,
    ) -> types.InlineKeyboardMarkup:
        keyboard = []
        if status:
            keyboard.append(
                [make_button(text=status, callback_data=f"controls status {chat_id}",
                             style=enums.ButtonStyle.PRIMARY)]
            )
        elif timer:
            keyboard.append(
                [make_button(text=timer, callback_data=f"controls status {chat_id}",
                             style=enums.ButtonStyle.PRIMARY)]
            )

        if not remove:
            keyboard.append(
                [
                    make_button(text="▷", callback_data=f"controls resume {chat_id}",
                                style=enums.ButtonStyle.SUCCESS),
                    make_button(text="II", callback_data=f"controls pause {chat_id}",
                                style=enums.ButtonStyle.PRIMARY),
                    make_button(text="⥁", callback_data=f"controls replay {chat_id}",
                                style=enums.ButtonStyle.PRIMARY),
                    make_button(text="‣‣I", callback_data=f"controls skip {chat_id}",
                                style=enums.ButtonStyle.PRIMARY, disabled=not has_next),
                    make_button(text="▢", callback_data=f"controls stop {chat_id}",
                                style=enums.ButtonStyle.DANGER),
                ]
            )
            keyboard.append(
                [
                    make_button(
                        text=autoplay_text,
                        callback_data=f"controls autoplay {chat_id}",
                        style=enums.ButtonStyle.SUCCESS if autoplay_on else enums.ButtonStyle.DANGER,
                    ),
                    make_button(
                        text="🎛 ꜰɪʟᴛᴇʀꜱ",
                        callback_data=f"filter open {chat_id}",
                        style=enums.ButtonStyle.PRIMARY,
                    ),
                ]
            )
        return self.ikm(keyboard)

    def filter_markup(self, chat_id: int, current: str = "none") -> types.InlineKeyboardMarkup:
        P, G, D = enums.ButtonStyle.PRIMARY, enums.ButtonStyle.SUCCESS, enums.ButtonStyle.DANGER
        presets = [
            ("Normal", "none"),
            ("Bass Boost", "bass"),
            ("Nightcore", "nightcore"),
            ("8D Audio", "8d"),
            ("Slowed + Reverb", "slowed"),
            ("Treble", "treble"),
            ("Karaoke", "karaoke"),
            ("Soft", "soft"),
        ]
        rows = []
        for i in range(0, len(presets), 2):
            row = []
            for label, key in presets[i:i + 2]:
                active = current == key
                row.append(
                    make_button(
                        text=f"{'✅ ' if active else ''}{label}",
                        callback_data=f"filter set {chat_id} {key}",
                        style=G if active else P,
                    )
                )
            rows.append(row)
        rows.append([make_button(text="✖ Close", callback_data=f"controls close {chat_id}", style=D)])
        return self.ikm(rows)

    def vote_skip_markup(self, chat_id: int, count: int, required: int) -> types.InlineKeyboardMarkup:
        return self.ikm(
            [
                [
                    make_button(
                        text=f"🗳 Vote Skip ({count}/{required})",
                        callback_data=f"vskip {chat_id}",
                        style=enums.ButtonStyle.PRIMARY,
                    )
                ]
            ]
        )

    def help_markup(
        self, _lang: dict, back: bool = False, page: int = 1
    ) -> types.InlineKeyboardMarkup:
        """Help menu, 2 pages. back=True -> keyboard shown inside a section."""
        P, G, D = enums.ButtonStyle.PRIMARY, enums.ButtonStyle.SUCCESS, enums.ButtonStyle.DANGER

        def sec(i, cb):
            return make_button(text=_lang[f"help_{i}"], callback_data=f"help {cb} {page}", style=P)

        def nav(text, data, style):
            return make_button(text=text, callback_data=data, style=style)

        back_btn = _lang["back"]
        if back:
            rows = [[nav(back_btn, f"help page {page}", P), nav(_lang["close"], "help close", D)]]
        elif page == 2:
            rows = [
                [sec(6, "queue"), sec(7, "stats")],
                [sec(8, "sudo")],
                [nav(back_btn, "help page 1", P), nav(_lang["close"], "help close", D)],
            ]
        else:
            rows = [
                [sec(0, "admins"), sec(1, "auth")],
                [sec(2, "blist"), sec(3, "lang")],
                [sec(4, "ping"), sec(5, "play")],
                [nav(back_btn, "help close", P),
                 nav(_lang.get("next", "𝐍𝖾𝗑𝗍 ➻"), "help page 2", G)],
            ]
        return self.ikm(rows)

    def lang_markup(self, _lang: str) -> types.InlineKeyboardMarkup:
        langs = lang.get_languages()

        btns = [
            make_button(
                text=f"{name} ({code}) {'✔️' if code == _lang else ''}",
                callback_data=f"lang_change {code}",
                style=enums.ButtonStyle.SUCCESS if code == _lang else enums.ButtonStyle.PRIMARY,
            )
            for code, name in langs.items()
        ]
        rows = [btns[i : i + 2] for i in range(0, len(btns), 2)]
        return self.ikm(rows)

    def ping_markup(self, text: str) -> types.InlineKeyboardMarkup:
        return self.ikm(
            [[make_button(text=text, url=config.SUPPORT_CHAT, style=enums.ButtonStyle.PRIMARY)]]
        )

    def play_queued(
        self, chat_id: int, item_id: str, _text: str
    ) -> types.InlineKeyboardMarkup:
        return self.ikm(
            [
                [
                    make_button(
                        text=_text,
                        callback_data=f"controls force {chat_id} {item_id}",
                        style=enums.ButtonStyle.SUCCESS,
                    )
                ]
            ]
        )

    def queue_markup(
        self, chat_id: int, _text: str, playing: bool, page: int = 1, total_pages: int = 1
    ) -> types.InlineKeyboardMarkup:
        _action = "pause" if playing else "resume"
        _style = enums.ButtonStyle.PRIMARY if playing else enums.ButtonStyle.SUCCESS
        rows = [[make_button(text=_text, callback_data=f"controls {_action} {chat_id} q", style=_style)]]
        if total_pages > 1:
            nav = [
                make_button(
                    text="◀️ Prev",
                    callback_data=f"qpage {chat_id} {max(1, page - 1)}",
                    style=enums.ButtonStyle.PRIMARY,
                    disabled=(page <= 1),
                ),
                make_button(
                    text=f"{page}/{total_pages}",
                    callback_data=f"controls status {chat_id}",
                    style=enums.ButtonStyle.PRIMARY,
                ),
                make_button(
                    text="Next ▶️",
                    callback_data=f"qpage {chat_id} {min(total_pages, page + 1)}",
                    style=enums.ButtonStyle.PRIMARY,
                    disabled=(page >= total_pages),
                ),
            ]
            rows.append(nav)
        return self.ikm(rows)

    def settings_markup(
        self, lang: dict, admin_only: bool, cmd_delete: bool, language: str, chat_id: int
    ) -> types.InlineKeyboardMarkup:
        return self.ikm(
            [
                [
                    make_button(
                        text=lang["play_mode"] + " ➜",
                        callback_data="settings",
                        style=enums.ButtonStyle.PRIMARY,
                    ),
                    make_button(text=str(admin_only), callback_data="settings play",
                                style=enums.ButtonStyle.SUCCESS),
                ],
                [
                    make_button(
                        text=lang["cmd_delete"] + " ➜",
                        callback_data="settings",
                        style=enums.ButtonStyle.PRIMARY,
                    ),
                    make_button(text=str(cmd_delete), callback_data="settings delete",
                                style=enums.ButtonStyle.SUCCESS),
                ],
                [
                    make_button(
                        text=lang["language"] + " ➜",
                        callback_data="settings",
                        style=enums.ButtonStyle.PRIMARY,
                    ),
                    make_button(text=lang_codes.get(language, language), callback_data="language",
                                style=enums.ButtonStyle.SUCCESS),
                ],
            ]
        )

    def start_key(
        self, lang: dict, private: bool = False
    ) -> types.InlineKeyboardMarkup:
        rows = [
            [
                make_button(
                    text=lang["add_me"],
                    url=f"https://t.me/{app.username}?startgroup=true",
                    style=enums.ButtonStyle.SUCCESS,
                )
            ],
            [make_button(text=lang["help"], callback_data="help",
                         style=enums.ButtonStyle.PRIMARY)],
            [
                make_button(text=lang["support"], url=config.SUPPORT_CHAT,
                            style=enums.ButtonStyle.SUCCESS),
                make_button(text=lang["channel"], url=config.SUPPORT_CHANNEL,
                            style=enums.ButtonStyle.DANGER),
            ],
        ]
        if private:
            rows += [
                [
                    make_button(
                        text=lang["source"],
                        callback_data="source_menu",
                        style=enums.ButtonStyle.PRIMARY,
                    )
                ]
            ]
        else:
            rows += [[make_button(text=lang["language"], callback_data="language",
                                  style=enums.ButtonStyle.PRIMARY)]]
        return self.ikm(rows)

    def source_markup(self, lang: dict) -> types.InlineKeyboardMarkup:
        return self.ikm(
            [
                [
                    make_button(text="👑 𝐎𝗐𝗇𝖾𝗋", url=config.OWNER_URL,
                                style=enums.ButtonStyle.PRIMARY),
                    make_button(text="💻 𝐃𝖾𝗏𝖾𝗅𝗈𝗉𝖾𝗋", url=config.DEV_URL,
                                style=enums.ButtonStyle.PRIMARY),
                ],
                [
                    make_button(text="🔧 𝐒𝗈𝗎𝗋𝖼𝖾 𝐂𝗈𝖽𝖾", url=config.SOURCE_URL,
                                style=enums.ButtonStyle.PRIMARY),
                    make_button(text="💬 𝐀𝗇𝗒 𝐐𝗎𝖾𝗌𝗍𝗂𝗈𝗇", url=config.ASK_BOT_URL,
                                style=enums.ButtonStyle.PRIMARY),
                ],
                [
                    make_button(text=lang.get("back", "⇲ 𝐁𝖺𝖼𝗄"), callback_data="source_back",
                                style=enums.ButtonStyle.SUCCESS),
                    make_button(text=lang.get("close", "❌ 𝐂𝗅𝗈𝗌𝖾"), callback_data="help close",
                                style=enums.ButtonStyle.DANGER),
                ],
            ]
        )

    def yt_key(self, link: str) -> types.InlineKeyboardMarkup:
        return self.ikm(
            [
                [
                    make_button(text="❐", copy_text=link, style=enums.ButtonStyle.PRIMARY),
                    make_button(text="Youtube", url=link, style=enums.ButtonStyle.DANGER),
                ],
            ]
        )
