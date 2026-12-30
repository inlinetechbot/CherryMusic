# Copyright (c) 2026-present CherryMusic
# Licensed under the MIT License.
# This file is part of CherryMusic

"""Metadata resolver for Spotify, Apple Music, SoundCloud, and JioSaavn URLs."""

import html
import json
import re
from typing import Optional

import aiohttp

from opus import logger

_PLATFORM_RE = re.compile(
    r"https?://(?:open\.spotify\.com|music\.apple\.com|soundcloud\.com|on\.soundcloud\.com|"
    r"(?:www\.)?jiosaavn\.com|music\.youtube\.com)/[^\s]+",
    re.IGNORECASE,
)

_EXT_MUSIC_RE = re.compile(
    r"https?://(?:open\.spotify\.com|music\.apple\.com|soundcloud\.com|on\.soundcloud\.com|"
    r"(?:www\.)?jiosaavn\.com)/[^\s]+",
    re.IGNORECASE,
)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def is_external_music_url(url: str) -> bool:
    """Return True if URL is a Spotify/Apple Music/SoundCloud/JioSaavn link."""
    return bool(url and _EXT_MUSIC_RE.search(url))


def _meta_content(page: str, prop: str) -> str:
    patterns = (
        rf'<meta[^>]+(?:property|name)=["\']{re.escape(prop)}["\'][^>]+content=["\']([^"\']+)["\']',
        rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{re.escape(prop)}["\']',
    )
    for pat in patterns:
        m = re.search(pat, page, re.IGNORECASE)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


async def _fetch_text(url: str, timeout: int = 10) -> Optional[str]:
    try:
        async with aiohttp.ClientSession(headers=_HEADERS) as session:
            async with session.get(
                url, timeout=aiohttp.ClientTimeout(total=timeout), allow_redirects=True
            ) as resp:
                if resp.status != 200:
                    return None
                return await resp.text(errors="replace")
    except Exception as e:
        logger.warning(f"[Resolver] fetch error for {url}: {e}")
        return None


async def _fetch_json(url: str, params: dict | None = None, timeout: int = 10):
    try:
        async with aiohttp.ClientSession(headers=_HEADERS) as session:
            async with session.get(
                url, params=params, timeout=aiohttp.ClientTimeout(total=timeout)
            ) as resp:
                if resp.status != 200:
                    return None
                return await resp.json(content_type=None)
    except Exception as e:
        logger.warning(f"[Resolver] json error for {url}: {e}")
        return None


async def resolve_query(url: str) -> list[str]:
    """
    Resolve an external music URL into a list of clean 'Title Artist' search queries.
    Supports single tracks and public playlists/albums where available.
    """
    clean_url = url.split("?")[0].strip()

    # 1. Spotify (embed page & oEmbed require no API key)
    if "open.spotify.com" in clean_url:
        queries = await _resolve_spotify(clean_url)
        if queries:
            return queries

    # 2. SoundCloud (oEmbed)
    if "soundcloud.com" in clean_url:
        data = await _fetch_json(
            "https://soundcloud.com/oembed", {"format": "json", "url": clean_url}
        )
        if isinstance(data, dict) and data.get("title"):
            author = data.get("author_name") or ""
            q = f"{data['title']} {author}".strip()
            return [q]

    # 3. Apple Music / JioSaavn / generic OpenGraph page metadata
    page = await _fetch_text(clean_url)
    if page:
        # Apple Music song/album meta
        title = _meta_content(page, "og:title") or _meta_content(page, "twitter:title")
        desc = _meta_content(page, "og:description") or _meta_content(page, "description")
        if title:
            # Clean Apple Music suffix like "Song - Single by Artist | Apple Music"
            cleaned = re.sub(
                r"\s*(?:\||on Apple Music|Apple Music|JioSaavn).*$", "", title, flags=re.I
            ).strip()
            artist = ""
            if "by " in desc:
                m = re.search(r"by\s+([^·•|\n,]+)", desc, re.I)
                if m:
                    artist = m.group(1).strip()
            return [f"{cleaned} {artist}".strip()]

    return []


async def _resolve_spotify(url: str) -> list[str]:
    # Try Spotify Embed page first (contains JSON tracklist for playlists/albums too)
    embed_url = url.replace("open.spotify.com/", "open.spotify.com/embed/")
    page = await _fetch_text(embed_url)
    if page:
        m = re.search(
            r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>',
            page,
            re.DOTALL | re.IGNORECASE,
        )
        if m:
            try:
                data = json.loads(m.group(1))
                entity = (
                    data.get("props", {})
                    .get("pageProps", {})
                    .get("state", {})
                    .get("data", {})
                    .get("entity", {})
                )
                track_list = entity.get("trackList") or []
                if track_list:
                    out = []
                    for item in track_list:
                        t = (item.get("title") or "").strip()
                        sub = (item.get("subtitle") or "").strip()
                        if t:
                            out.append(f"{t} {sub}".strip())
                    if out:
                        return out
                title = (entity.get("title") or entity.get("name") or "").strip()
                subtitle = (entity.get("subtitle") or "").strip()
                if title:
                    return [f"{title} {subtitle}".strip()]
            except Exception:
                pass

    # Fallback: Spotify oEmbed
    oembed = await _fetch_json("https://open.spotify.com/oembed", {"url": url})
    if isinstance(oembed, dict) and oembed.get("title"):
        return [oembed["title"].strip()]
    return []
