# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic


import json
from functools import wraps
from pathlib import Path

from pyrogram import errors

from opus import db, logger

lang_codes = {
    "ar": "العربية",
    "de": "Deutsch",
    "en": "English",
    "es": "Español",
    "fr": "Français",
    "hi": "हिन्दी",
    "ja": "日本語",
    "my": "မြန်မာဘာသာ",
    "pa": "ਪੰਜਾਬੀ",
    "pt": "Português",
    "ru": "Русский",
    "tr": "Türkçe",
    "zh": "中文",
}


class Language:
    """
    Language class for managing multilingual support using JSON language files.
    """

    def __init__(self):
        self.lang_codes = lang_codes
        self.lang_dir = Path("opus/locales")
        self.languages = self.load_files()

    def load_files(self):
        languages = {}
        lang_files = {file.stem: file for file in self.lang_dir.glob("*.json")}
        en_path = self.lang_dir / "en.json"
        en_base = {}
        if en_path.exists():
            with open(en_path, "r", encoding="utf-8") as f:
                en_base = json.load(f)

        for lang_code, lang_file in lang_files.items():
            with open(lang_file, "r", encoding="utf-8") as file:
                data = json.load(file)
            if en_base and lang_code != "en":
                merged = dict(en_base)
                merged.update(data)
                data = merged
            languages[lang_code] = data
        logger.info(f"Loaded languages: {', '.join(sorted(languages.keys()))}")
        return languages

    async def get_lang(self, chat_id: int) -> dict:
        lang_code = await db.get_lang(chat_id)
        return self.languages.get(lang_code) or self.languages.get("en", {})

    def get_languages(self) -> dict:
        files = {f.stem for f in self.lang_dir.glob("*.json")}
        return {code: self.lang_codes.get(code, code) for code in sorted(files)}

    def language(self):
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                fallen = next(
                    (
                        arg
                        for arg in args
                        if hasattr(arg, "chat") or hasattr(arg, "message")
                    ),
                    None,
                )

                if not fallen or not getattr(fallen, "from_user", None):
                    return

                chat = None
                if hasattr(fallen, "chat"):
                    chat = fallen.chat
                elif hasattr(fallen, "message") and fallen.message:
                    chat = fallen.message.chat

                if not chat:
                    return

                if chat.id in db.blacklisted:
                    logger.info(f"Chat {chat.id} is blacklisted, leaving...")
                    return await chat.leave()

                lang_dict = await self.get_lang(chat.id)
                setattr(fallen, "lang", lang_dict)
                try:
                    return await func(*args, **kwargs)
                except (
                    errors.ChannelPrivate,
                    errors.MessageIdInvalid,
                    errors.MessageNotModified,
                ):
                    return
                except (
                    errors.Forbidden,
                    errors.ChatWriteForbidden,
                ):
                    return

            return wrapper

        return decorator
