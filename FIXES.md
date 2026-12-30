# Changelog & Bug Fixes (v4.0.0)

## Bug Fixes Applied
1. **`opus/plugins/sudoers.py`**: Fixed `/listsudo` crash when `OWNER_ID` is a list of IDs (`app.owner`).
2. **`opus/plugins/queue.py`**: Fixed `if thumb:` bug (now checks `if _thumb:`) so `THUMB_GEN=False` no longer crashes `/queue`.
3. **`opus/core/telegram.py`**: Fixed `NoneType` `.split()` / `.startswith()` crashes on Telegram voice notes and unnamed media files; cleans up partial files on cancel.
4. **`opus/core/mongo.py`**: Fixed `ValueError` in `set_cmd_delete`, `del_blacklist`, `get_assistant`, and fixed inverted logic in `set_play_mode(remove=True)`.
5. **`config.py`**: Safe `OWNER_ID` parsing (`_parse_int_list`), flexible `COOKIES_URL` support (any HTTP/HTTPS raw cookie link), `CACHE_ID`/`CASH_ID` alias support, and `TURSO_DATABASES` parser.
6. **`opus/core/lang.py` & `opus/locales/*.json`**: Added safe `"en"` fallback and synced all 13 locale files so zero `KeyError` crashes occur on non-English groups.
7. **`opus/plugins/callbacks.py`**: Fixed classic photo vs text player editing (`edit_message_caption` vs `edit_message_text`) and null-safe HTML extraction.
8. **`opus/plugins/misc.py`**: Added exception handling in `vc_watcher`, non-blocking background preload in `update_timer`, and `24/7` mode awareness.
9. **`opus/plugins/joinrequest.py`, `welcome.py`, `play.py`, `active.py`**: Escaped user/chat/track titles with `html.escape()` to prevent HTML parse failures.
10. **`opus/plugins/start.py` & `userbot.py`**: Removed leftover `print("[DEBUG] ...")` statements, removed `cbdebug.py`, and removed hardcoded `@fallenx` auto-join.
11. **`render.yml` & `sample.env`**: Fixed `uv sync --frozen` lock mismatch and `PUSDL_KEY` / `CACHE_ID` env typos.

## New Upgrades Added
- **Telegram Bot API 9.x – 10.5 Layer (`opus/helpers/_botapi.py`, `_rich.py`, `_inline.py`)**:
  - Bot API 10.1+ Rich Tables (`send_table_card`) for `/queue` and `/activevc`.
  - Bot API 10.2 Ephemeral alerts/replies (`send_ephemeral`) with auto-delete fallback.
  - Bot API 10.3+ Disabled button states (`DisabledButton` / `disabled=True`) with safe fallback.
  - Bot API 9.x Private Chat Forum Topics routing for Owner join-request alerts (`send_dm_topic`).
  - Bot API 10.5 `set_my_settings` startup sync (`BOT_SET_SETTINGS=True`).
  - Bot API 10.0 optional Guest Mode plugin (`opus/plugins/guest.py`).
- **Audio Filters (`opus/plugins/filters.py`)**: `/filter`, `/bass`, `/nightcore`, `/8d`, `/slowed`, `/treble`, `/karaoke`, `/soft`, `/speed`, `/resetfilter`.
- **Live Lyrics (`opus/plugins/lyrics.py`)**: `/lyrics [song]` powered by `lrclib.net` & `lyrics.ovh`.
- **Full Queue Controls (`opus/plugins/queue.py`)**: `/shuffle`, `/remove`, `/move`, `/jump`, `/clear`, `/prev` + paginated queue buttons.
- **Vote Skip (`opus/plugins/voteskip.py`)**: `/vskip` with interactive vote counter.
- **24/7 Mode & Auto-Resume (`opus/plugins/mode247.py`, `calls.py`)**: `/247` + MongoDB VC state persistence & automatic resume after restarts.
- **Multi-Platform Resolver (`opus/core/resolver.py`)**: Spotify, Apple Music, SoundCloud & JioSaavn URL resolution.
- **Turso Cache Wired (`opus/core/cache.py`, `youtube.py`)**: Multi-DB Turso libSQL caching integrated into the download pipeline.
