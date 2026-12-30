import json
from os import getenv
from dotenv import load_dotenv

load_dotenv()


def _parse_int_list(raw: str) -> list[int]:
    """Parse a comma- or space-separated list of integer IDs safely."""
    ids = []
    for part in raw.replace(",", " ").split():
        part = part.strip()
        if part.lstrip("-").isdigit():
            ids.append(int(part))
    return ids


def _parse_turso_databases() -> list[dict]:
    """Load Turso databases from TURSO_DATABASES JSON or TURSO_URL(_N)/TURSO_TOKEN(_N)."""
    raw_json = getenv("TURSO_DATABASES", "").strip()
    if raw_json:
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, list):
                return [
                    {"url": d["url"].strip(), "token": d["token"].strip()}
                    for d in parsed
                    if isinstance(d, dict) and d.get("url") and d.get("token")
                ]
        except Exception:
            pass

    dbs = []
    base_url = getenv("TURSO_URL", "").strip()
    base_tok = getenv("TURSO_TOKEN", "").strip()
    if base_url and base_tok:
        dbs.append({"url": base_url, "token": base_tok})

    for i in range(1, 10):
        u = getenv(f"TURSO_URL_{i}", "").strip()
        t = getenv(f"TURSO_TOKEN_{i}", "").strip()
        if u and t:
            dbs.append({"url": u, "token": t})
    return dbs


class Config:
    def __init__(self):
        self.API_ID = int(getenv("API_ID", 0) or 0)
        self.API_HASH = getenv("API_HASH")

        self.BOT_TOKEN = getenv("BOT_TOKEN")
        self.MONGO_URL = getenv("MONGO_URL")

        self.LOGGER_ID = int(getenv("LOGGER_ID", 0) or 0)
        self.OWNER_ID = _parse_int_list(getenv("OWNER_ID", ""))

        self.DURATION_LIMIT = int(getenv("DURATION_LIMIT", 60) or 60) * 60
        self.QUEUE_LIMIT = int(getenv("QUEUE_LIMIT", 20) or 20)
        self.PLAYLIST_LIMIT = int(getenv("PLAYLIST_LIMIT", 20) or 20)
        self.STICKER_ID = getenv("STICKER_ID", "")
        self.SESSION1 = getenv("SESSION", None)
        self.SESSION2 = getenv("SESSION2", None)
        self.SESSION3 = getenv("SESSION3", None)

        self.SUPPORT_CHANNEL = getenv("SUPPORT_CHANNEL", "https://t.me/Alfabots_update")
        self.SUPPORT_CHAT = getenv("SUPPORT_CHAT", "https://t.me/Alfabots_support")

        self.OWNER_URL = getenv("OWNER_URL", "https://t.me/realitywasalie")
        self.DEV_URL = getenv("DEV_URL", "https://t.me/UffSexyboi")
        self.SOURCE_URL = getenv("SOURCE_URL", "https://github.com/inlinetechbot/CherryMusic")
        self.ASK_BOT_URL = getenv("ASK_BOT_URL", "https://t.me/MissLisaz1bot")
        self.CREDIT_TEXT = getenv("CREDIT_TEXT", "CherryMusic")
        self.CREDIT_URL = getenv("CREDIT_URL", self.SOURCE_URL)

        self.AUTO_LEAVE: bool = getenv("AUTO_LEAVE", "False").lower() == "true"
        self.AUTO_END: bool = getenv("AUTO_END", "False").lower() == "true"
        self.AUTO_RESUME: bool = getenv("AUTO_RESUME", "True").lower() == "true"
        self.EPHEMERAL_MODE: bool = getenv("EPHEMERAL_MODE", "True").lower() == "true"
        self.BOT_SET_SETTINGS: bool = getenv("BOT_SET_SETTINGS", "False").lower() == "true"
        self.DM_TOPICS: bool = getenv("DM_TOPICS", "True").lower() == "true"
        self.VOTE_SKIP_COUNT: int = max(1, int(getenv("VOTE_SKIP_COUNT", 3) or 3))

        self.THUMB_GEN: bool = getenv("THUMB_GEN", "True").lower() == "true"
        self.VIDEO_PLAY: bool = getenv("VIDEO_PLAY", "True").lower() == "true"

        self.LANG_CODE = getenv("LANG_CODE", "en")

        self.COOKIES_URL = [
            url.strip()
            for url in getenv("COOKIES_URL", "").replace(",", " ").split()
            if url.strip().startswith(("http://", "https://"))
        ]
        self.DEFAULT_THUMB = getenv(
            "DEFAULT_THUMB", "https://te.legra.ph/file/3e40a408286d4eda24191.jpg"
        )
        self.PING_IMG = getenv("PING_IMG", "https://files.catbox.moe/ynwsxi.png")
        self.WELCOME_IMG = getenv("WELCOME_IMG", "https://files.catbox.moe/kdeoz4.jpg")
        self.RQ_IMG_URL = getenv("RQ_IMG_URL", "https://files.catbox.moe/payr5b.png")
        self.START_IMG = getenv("START_IMG", "").split()
        self.START_VIDEO = getenv("START_VIDEO", "").split()
        self.CASH_ID = int(getenv("CASH_ID", 0) or getenv("CACHE_ID", 0) or 0)
        self.TURSO_DATABASES = _parse_turso_databases()

    def check(self):
        missing = [
            var
            for var in [
                "API_ID",
                "API_HASH",
                "BOT_TOKEN",
                "MONGO_URL",
                "LOGGER_ID",
                "OWNER_ID",
                "SESSION1",
            ]
            if not getattr(self, var)
        ]
        if missing:
            raise SystemExit(
                f"Missing required environment variables: {', '.join(missing)}"
            )
