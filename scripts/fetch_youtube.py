#!/usr/bin/env python3
"""Fetch new YouTube videos from RSS feeds and save transcripts to pending_videos.json."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from youtube_transcript_api import YouTubeTranscriptApi

ROOT = Path(__file__).resolve().parent.parent
CHANNELS_PATH = ROOT / "channels.json"
PROCESSED_PATH = ROOT / "processed.json"
PENDING_PATH = ROOT / "pending_videos.json"

RSS_URL_TEMPLATE = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
PREFERRED_LANGUAGES = ("vi", "en")


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        return default
    return json.loads(raw)


def save_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def format_timestamp(seconds: float) -> str:
    total = max(0, int(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def format_transcript_items(items: Any) -> str:
    lines: list[str] = []
    for item in items:
        if isinstance(item, dict):
            text = str(item.get("text", "")).strip()
            start = item.get("start")
        else:
            text = str(getattr(item, "text", "")).strip()
            start = getattr(item, "start", None)

        text = " ".join(text.split())
        if not text:
            continue

        if start is not None:
            lines.append(f"[{format_timestamp(float(start))}] {text}")
        else:
            lines.append(text)
    return "\n".join(lines)


def fetch_transcript(video_id: str) -> tuple[bool, str]:
    """Fetch transcript preferring manual vi/en, then auto-generated vi/en, then any available."""
    try:
        # Support both youtube-transcript-api >= 1.0 (instance .list) and 0.6.x (class .list_transcripts)
        if hasattr(YouTubeTranscriptApi, "list_transcripts"):
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        else:
            transcript_list = YouTubeTranscriptApi().list(video_id)
    except Exception as exc:
        print(f"  [transcript] Could not list transcripts for {video_id}: {exc}", file=sys.stderr)
        return False, ""

    selected = None
    for finder in (
        lambda: transcript_list.find_manually_created_transcript(list(PREFERRED_LANGUAGES)),
        lambda: transcript_list.find_generated_transcript(list(PREFERRED_LANGUAGES)),
        lambda: transcript_list.find_transcript(list(PREFERRED_LANGUAGES)),
        lambda: next(iter(transcript_list)),
    ):
        try:
            selected = finder()
            if selected is not None:
                break
        except Exception:
            continue

    if selected is None:
        return False, ""

    try:
        items = selected.fetch()
        formatted = format_transcript_items(items)
        if formatted:
            return True, formatted
    except Exception as exc:
        print(f"  [transcript] Failed fetching transcript for {video_id}: {exc}", file=sys.stderr)

    return False, ""


def fetch_channel_entries(channel_id: str) -> list[dict[str, str]]:
    url = RSS_URL_TEMPLATE.format(channel_id=channel_id)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; YouTubeNotesBot/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    entries: list[dict[str, str]] = []
    for entry in root.findall("atom:entry", ATOM_NS):
        video_id_el = entry.find("yt:videoId", ATOM_NS)
        title_el = entry.find("atom:title", ATOM_NS)
        published_el = entry.find("atom:published", ATOM_NS)
        if video_id_el is None or not video_id_el.text:
            continue

        video_id = video_id_el.text.strip()
        title = (title_el.text or "").strip() if title_el is not None else video_id
        published_raw = (published_el.text or "").strip() if published_el is not None else ""
        published = published_raw[:10] if len(published_raw) >= 10 else published_raw

        entries.append(
            {
                "video_id": video_id,
                "title": title,
                "published": published,
                "url": f"https://www.youtube.com/watch?v={video_id}",
            }
        )
    return entries


def main() -> int:
    channels = load_json(CHANNELS_PATH, [])
    processed = load_json(PROCESSED_PATH, [])
    pending = load_json(PENDING_PATH, [])

    processed_ids = {
        str(item["video_id"]).strip()
        for item in processed
        if isinstance(item, dict) and item.get("video_id")
    } | {str(item).strip() for item in processed if isinstance(item, str)}

    pending_ids = {
        str(item["video_id"]).strip()
        for item in pending
        if isinstance(item, dict) and item.get("video_id")
    }

    seen_ids = processed_ids | pending_ids
    new_videos: list[dict[str, Any]] = []

    for channel in channels:
        if not isinstance(channel, dict) or not channel.get("enabled", False):
            continue

        channel_name = str(channel.get("name", "")).strip()
        slug = str(channel.get("slug", "")).strip()
        channel_id = str(channel.get("channel_id", "")).strip()

        if not channel_id or not slug or channel_id.startswith("REPLACE_"):
            print(f"[skip] Invalid channel config: {channel_name or slug}", file=sys.stderr)
            continue

        print(f"[rss] Checking {channel_name} ({channel_id})")
        try:
            entries = fetch_channel_entries(channel_id)
        except (urllib.error.URLError, ET.ParseError, TimeoutError) as exc:
            print(f"[error] Failed fetching RSS for {channel_name}: {exc}", file=sys.stderr)
            continue

        for entry in entries:
            video_id = entry["video_id"]
            if video_id in seen_ids:
                continue

            print(f"  [new] {video_id} — {entry['title']}")
            has_transcript, transcript = fetch_transcript(video_id)
            new_videos.append(
                {
                    "channel_name": channel_name,
                    "slug": slug,
                    "video_id": video_id,
                    "title": entry["title"],
                    "published": entry["published"],
                    "url": entry["url"],
                    "has_transcript": has_transcript,
                    "transcript": transcript,
                }
            )
            seen_ids.add(video_id)

    if new_videos:
        # Preserve any existing pending videos that have not been summarized yet.
        updated_pending = list(pending) + new_videos
        save_json(PENDING_PATH, updated_pending)
        print(f"[done] Added {len(new_videos)} new video(s) to {PENDING_PATH.name}.")
    else:
        if not PENDING_PATH.exists():
            save_json(PENDING_PATH, pending)
        print("[done] No new videos found.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
