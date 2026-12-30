<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:ff4da6,50:9d4edd,100:240046&height=210&section=header&text=CherryMusic%20v4.0&fontSize=56&fontColor=ffffff&fontAlignY=38&desc=Next-Gen%20Telegram%20Voice%20%26%20Video%20Streaming%20System&descAlignY=60&descSize=18&animation=fadeIn" width="100%" alt="CherryMusic Banner"/>

<br/>

<a href="https://github.com/inlinetechbot/CherryMusic/stargazers">
  <img src="https://img.shields.io/github/stars/inlinetechbot/CherryMusic?style=for-the-badge&logo=github&color=ff4da6&labelColor=160a18" alt="Stars"/>
</a>
<a href="https://github.com/inlinetechbot/CherryMusic/network/members">
  <img src="https://img.shields.io/github/forks/inlinetechbot/CherryMusic?style=for-the-badge&logo=github&color=9d4edd&labelColor=160a18" alt="Forks"/>
</a>
<a href="https://github.com/inlinetechbot/CherryMusic/blob/main/LICENSE">
  <img src="https://img.shields.io/badge/License-MIT-ff4da6?style=for-the-badge&labelColor=160a18" alt="MIT License"/>
</a>
<a href="https://www.python.org/">
  <img src="https://img.shields.io/badge/Python-3.10%2B-9d4edd?style=for-the-badge&logo=python&logoColor=white&labelColor=160a18" alt="Python"/>
</a>
<a href="https://core.telegram.org/bots/api">
  <img src="https://img.shields.io/badge/Bot%20API-10.5%20Ready-ff4da6?style=for-the-badge&logo=telegram&logoColor=white&labelColor=160a18" alt="Bot API 10.5"/>
</a>

<br/><br/>

**CherryMusic** is a high-performance, crash-hardened Telegram Group Calls music & video streaming bot built with **Kurigram**, **Py-TgCalls**, **FFmpeg**, and **Telegram Bot API 9.x – 10.5** capabilities — designed for ultra-low latency, rich interactive UI, and rock-solid multi-tier caching.

</div>

---

## ✨ Highlights & Core Architecture

<table>
<tr>
<td width="50%">

### 🎵 Multi-Source Streaming
- **YouTube & YouTube Music** (API race + `yt-dlp` fallback)
- **Spotify** (Tracks, Albums & Public Playlists)
- **Apple Music**, **SoundCloud** & **JioSaavn**
- **Direct Telegram Audio / Video / Voice** & **M3U8 Live Streams**
- **Zero-Gap Preloading** & **Multi-Assistant Support**

</td>
<td width="50%">

### 🎛️ Studio Audio & Smart Queue
- **Live FFmpeg Filters:** `Bass Boost`, `Nightcore`, `8D Audio`, `Slowed + Reverb`, `Treble`, `Karaoke`, `Soft` & custom `Speed`
- **Full Queue Control:** `/shuffle`, `/remove`, `/move`, `/jump`, `/prev`, `/clear`
- **Vote Skip (`/vskip`)** & **Smart Autoplay**
- **24/7 VC Mode (`/247`)** + **Auto-Resume on Restart**

</td>
</tr>
</table>

---

## 🚀 Telegram Bot API 9.x – 10.5 System Features

CherryMusic includes a dedicated capability layer ([`_botapi.py`](opus/helpers/_botapi.py) & [`_rich.py`](opus/helpers/_rich.py)) with automatic runtime detection and graceful fallbacks:

| Bot API Version | Feature | How CherryMusic Uses It |
| :--- | :--- | :--- |
| **Bot API 9.x** | **Private Chat Forum Topics** | Routes Owner Join Requests into dedicated DM topics (`has_topics_enabled`) |
| **Bot API 9.x** | **`sendMessageDraft`** | Progressive draft streaming helper for live text responses |
| **Bot API 10.0** | **Guest Mode** | Optional `@mention` search replies without joining chats ([`guest.py`](opus/plugins/guest.py)) |
| **Bot API 10.1** | **Rich Messages & Tables** | Styled glass player cards, collapsible queues, and Rich Table views for `/queue` & `/activevc` |
| **Bot API 10.2** | **Ephemeral Group Messages** | Keeps group chats clean by sending user-scoped alerts (with auto-delete fallback) |
| **Bot API 10.3+** | **Disabled Button States** | Shows unavailable navigation/skip actions cleanly without layout jumps |
| **Bot API 10.5** | **`setMySettings`** | Optional startup sync for inline mode, group permissions & private topics |

---

## 🗄️ 3-Tier Caching Pipeline

```text
Request (/play) ─▶ [0] Local Disk (downloads/)
                      │ miss
                      ▼
                   [1] Telegram Cache Group (CASH_ID + MongoDB file_id)
                      │ miss
                      ▼
                   [2] Turso libSQL Multi-DB Cache (Round-Robin + 8s Timeout)
                      │ miss
                      ▼
                   [3] Alone API Race (OPUSDL_URL) ─▶ yt-dlp Fallback (+ Cookies)
```

---

## 🎹 Commands Reference

<details>
<summary><b>🎧 Playback & Discovery</b></summary>

| Command | Description |
| :--- | :--- |
| `/play <song \| link \| reply>` | Stream audio in group voice chat (supports `-f` force play) |
| `/vplay <song \| link \| reply>` | Stream HD 720p video in group video chat |
| `/lyrics [song]` | Fetch lyrics for the current track or any search query |
| `/autoplay [on \| off]` | Toggle smart related-track autoplay when queue ends |
| `/loop <1-10 \| off>` | Loop the current track |
| `/seek <sec>` / `/seekback <sec>` | Seek forward or backward in the active stream |

</details>

<details>
<summary><b>🎛️ Audio Filters & Equalizer</b></summary>

| Command | Effect |
| :--- | :--- |
| `/filter` | Open interactive audio filter control panel |
| `/bass` | Toggle deep Bass Boost (`bass=g=12`) |
| `/nightcore` | Toggle high-tempo Nightcore effect |
| `/8d` | Toggle 360° 8D rotating audio (`apulsator`) |
| `/slowed` | Toggle Slowed + Reverb chill preset |
| `/treble` / `/karaoke` / `/soft` | Additional studio EQ presets |
| `/speed <0.5 - 2.0>` | Adjust playback speed dynamically |
| `/resetfilter` | Reset all audio effects back to Normal |

</details>

<details>
<summary><b>📋 Queue & Moderation Controls</b></summary>

| Command | Description |
| :--- | :--- |
| `/queue` / `/playing` | View paginated queue with Rich Table & playback controls |
| `/shuffle` | Shuffle upcoming queued tracks |
| `/remove <pos>` | Remove a specific track from the queue |
| `/move <from> <to>` | Reorder a track in the queue |
| `/jump <pos>` | Skip directly to a queued track |
| `/prev` / `/previous` | Replay the previous track from history |
| `/clear` | Clear all upcoming tracks |
| `/vskip` | Vote to skip the current track (for non-admin members) |
| `/247 [on \| off]` | Keep assistant in VC 24/7 & bypass auto-leave |
| `/playlist <save \| play \| list \| delete \| clear>` | Manage chat-saved custom playlists |
| `/auth` / `/unauth` / `/authlist` | Authorize non-admins to manage VC playback |
| `/settings` / `/lang` | Configure admin-only mode, command auto-delete, & 13 languages |

</details>

<details>
<summary><b>👑 Owner & Sudo Commands</b></summary>

| Command | Description |
| :--- | :--- |
| `/ac` / `/activevc` | View active voice chats count or Rich Table list |
| `/broadcast [-user] [-nochat] [-copy]` | Broadcast messages to groups/users |
| `/blacklist` / `/unblacklist` | Block or unblock chats/users |
| `/addsudo` / `/delsudo` / `/listsudo` | Manage sudo users (supports multiple `OWNER_ID`s) |
| `/logs` / `/logger [on \| off]` / `/restart` | Diagnostics and remote restart |

</details>

---

## ⚙️ Configuration & Deployment

### Prerequisites
- **Python 3.10+**
- **FFmpeg** & **Deno** available in `PATH`
- **MongoDB** URI (`MONGO_URL`)
- **Pyrogram / Kurigram Session String** (`SESSION`)

<details>
<summary><b>📋 Environment Variables (<code>.env</code>)</b></summary>

```env
# Required
API_ID=123456
API_HASH=your_api_hash
BOT_TOKEN=123456:ABC-DEF
OWNER_ID=123456789
LOGGER_ID=-1001234567890
MONGO_URL=mongodb+srv://user:pass@cluster.mongodb.net
SESSION=your_pyrogram_session_string

# Optional Caching & Download API
CASH_ID=-1001234567890
OPUSDL_URL=https://www.riteshyt.in
OPUSDL_KEY=your_api_key
COOKIES_URL=https://batbin.me/raw/your_cookies
TURSO_URL_1=https://your-db.turso.io
TURSO_TOKEN_1=your_turso_token

# Optional Features
AUTO_RESUME=True
EPHEMERAL_MODE=True
DM_TOPICS=True
BOT_SET_SETTINGS=False
VOTE_SKIP_COUNT=3
THUMB_GEN=True
VIDEO_PLAY=True
```

See [`sample.env`](sample.env) and [`config.py`](config.py) for all supported options.

</details>

<details>
<summary><b>🐧 Local / VPS Setup (uv)</b></summary>

```bash
git clone https://github.com/inlinetechbot/CherryMusic
cd CherryMusic

# Install uv
curl -Ls https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

# Sync dependencies & latest yt-dlp
uv lock --upgrade-package yt-dlp
uv sync

# Configure environment
cp sample.env .env
nano .env

# Run CherryMusic
bash start
```

</details>

<details>
<summary><b>🐳 Docker & Render / Heroku</b></summary>

```bash
docker build -t cherrymusic .
docker run -d --env-file .env --name cherrymusic cherrymusic
```

- **Render:** Use the included [`render.yml`](render.yml) blueprint.
- **Heroku:** Deploy via [`heroku.yml`](heroku.yml) container stack.

</details>

---

## 🌍 Multilingual Support

CherryMusic ships with **13 synchronized languages** (`en`, `hi`, `pa`, `ar`, `de`, `es`, `fr`, `ja`, `my`, `pt`, `ru`, `tr`, `zh`) with automatic English key fallback so commands never fail regardless of chat language.

---

## 📄 License

Licensed under the **MIT License** — see [`LICENSE`](LICENSE) for full details.

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:240046,50:9d4edd,100:ff4da6&height=110&section=footer" width="100%" alt="CherryMusic Footer"/>

**Built with ❤️ for Telegram Communities** — ⭐ Star the repository if CherryMusic powers your group!

</div>
