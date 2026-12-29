#!/usr/bin/env python3
"""Fetch new YouTube videos from RSS feeds, descriptions, and transcripts into pending_videos.json."""

from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import tempfile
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
ATOM_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}
PREFERRED_LANGUAGES = ("vi", "en")

TIMECODE_RE = re.compile(
    r"(?:(?P<h>\d{1,2}):)?(?P<m>\d{2}):(?P<s>\d{2})[.,]\d{3}\s*-->"
)
TAG_RE = re.compile(r"<[^>]+>")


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
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_transcript_items(items: Any) -> str:
    lines: list[str] = []
    last_text = ""
    for item in items:
        if isinstance(item, dict):
            text = str(item.get("text", "")).strip()
            start = item.get("start")
        else:
            text = str(getattr(item, "text", "")).strip()
            start = getattr(item, "start", None)

        text = html.unescape(" ".join(text.split()))
        if not text or text == last_text:
            continue
        last_text = text

        if start is not None:
            lines.append(f"[{format_timestamp(float(start))}] {text}")
        else:
            lines.append(text)
    return "\n".join(lines)


def parse_subtitle_text(raw: str) -> str:
    """Parse VTT/SRT subtitle text into deduplicated '[MM:SS] text' lines."""
    lines: list[str] = []
    current_ts: str | None = None
    last_text = ""

    for raw_line in raw.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Skip WebVTT headers and numeric SRT indices
        if line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE", "STYLE")):
            continue
        if line.isdigit():
            continue

        tc_match = TIMECODE_RE.match(line)
        if tc_match:
            hours = int(tc_match.group("h") or 0)
            minutes = int(tc_match.group("m"))
            seconds = int(tc_match.group("s"))
            total_seconds = hours * 3600 + minutes * 60 + seconds
            current_ts = format_timestamp(total_seconds)
            continue

        cleaned = TAG_RE.sub("", line)
        cleaned = html.unescape(" ".join(cleaned.split())).strip()
        if not cleaned or cleaned == last_text:
            continue

        # Skip rolling-caption duplicates where previous line is a prefix of the new line
        if lines and last_text and cleaned.startswith(last_text) and len(cleaned) > len(last_text):
            if current_ts is not None:
                lines[-1] = f"[{current_ts}] {cleaned}"
            else:
                lines[-1] = cleaned
            last_text = cleaned
            continue

        last_text = cleaned
        if current_ts is not None:
            lines.append(f"[{current_ts}] {cleaned}")
        else:
            lines.append(cleaned)

    return "\n".join(lines)


def fetch_transcript_via_api(video_id: str) -> tuple[bool, str, str]:
    """Method 1: fetch transcript using youtube-transcript-api."""
    try:
        # Support both youtube-transcript-api >= 1.0 (instance .list) and 0.6.x (class .list_transcripts)
        if hasattr(YouTubeTranscriptApi, "list_transcripts"):
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        else:
            transcript_list = YouTubeTranscriptApi().list(video_id)
    except Exception as exc:
        return False, "", f"youtube-transcript-api list failed: {exc}"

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
        return False, "", "youtube-transcript-api: no transcript tracks found"

    try:
        items = selected.fetch()
        formatted = format_transcript_items(items)
        if formatted:
            lang = getattr(selected, "language_code", "unknown")
            print(f"  [transcript:api] OK ({lang}, {len(formatted)} chars)")
            return True, formatted, ""
        return False, "", "youtube-transcript-api: transcript was empty"
    except Exception as exc:
        return False, "", f"youtube-transcript-api fetch failed: {exc}"


def fetch_transcript_via_ytdlp(video_id: str, url: str) -> tuple[bool, str, str]:
    """Method 2 (fallback): fetch subtitles using yt-dlp into /tmp."""
    try:
        with tempfile.TemporaryDirectory(prefix="yt_subs_", dir="/tmp") as tmp_dir:
            output_tpl = str(Path(tmp_dir) / "%(id)s.%(ext)s")
            cmd = [
                "yt-dlp",
                "--no-warnings",
                "--write-auto-sub",
                "--write-sub",
                "--sub-lang",
                "vi,en",
                "--sub-format",
                "vtt/srt",
                "--skip-download",
                "-o",
                output_tpl,
                url,
            ]
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=90,
                check=False,
            )

            sub_files = sorted(
                list(Path(tmp_dir).glob(f"{video_id}*.vtt"))
                + list(Path(tmp_dir).glob(f"{video_id}*.srt"))
            )
            if not sub_files:
                stderr_tail = (proc.stderr or proc.stdout or "").strip()[-500:]
                return (
                    False,
                    "",
                    f"yt-dlp exited {proc.returncode} with no subtitle file. Output: {stderr_tail}",
                )

            # Prefer Vietnamese subtitle file over English
            sub_files.sort(
                key=lambda p: (
                    0 if ".vi" in p.name else (1 if ".en" in p.name else 2),
                    0 if p.suffix == ".vtt" else 1,
                    p.name,
                )
            )
            chosen = sub_files[0]
            raw = chosen.read_text(encoding="utf-8", errors="replace")
            parsed = parse_subtitle_text(raw)
            if parsed:
                print(f"  [transcript:yt-dlp] OK ({chosen.name}, {len(parsed)} chars)")
                return True, parsed, ""
            return False, "", f"yt-dlp subtitle file {chosen.name} parsed empty"
    except FileNotFoundError:
        return False, "", "yt-dlp binary not found in PATH"
    except subprocess.TimeoutExpired:
        return False, "", "yt-dlp timed out after 90s"
    except Exception as exc:
        return False, "", f"yt-dlp unexpected error: {exc}"


def fetch_description_via_ytdlp(url: str) -> str:
    """Fallback to fetch full video description via yt-dlp when RSS description is empty."""
    try:
        proc = subprocess.run(
            ["yt-dlp", "--no-warnings", "--skip-download", "--print", "%(description)s", url],
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except Exception as exc:
        print(f"  [description:yt-dlp] Failed for {url}: {exc}", file=sys.stderr)
    return ""


def fetch_transcript(video_id: str, url: str) -> tuple[bool, str]:
    """Try youtube-transcript-api first, then fall back to yt-dlp."""
    ok, text, err1 = fetch_transcript_via_api(video_id)
    if ok:
        return True, text

    print(f"  [warn] Method 1 failed for {video_id}: {err1}", file=sys.stderr)
    print(f"  [info] Trying Method 2 (yt-dlp) for {video_id}...", file=sys.stderr)

    ok, text, err2 = fetch_transcript_via_ytdlp(video_id, url)
    if ok:
        return True, text

    print(
        f"  [error] Both transcript methods failed for {video_id} ({url})\n"
        f"    - Method 1 (youtube-transcript-api): {err1}\n"
        f"    - Method 2 (yt-dlp): {err2}",
        file=sys.stderr,
    )
    return False, ""


def fetch_channel_entries(channel_id: str) -> list[dict[str, str]]:
    url = RSS_URL_TEMPLATE.format(channel_id=channel_id)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; YouTubeNotesBot/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    entries: list[dict[str, str]] = []
    for entry in root.findall("atom:entry", ATOM_NS):
        video_id_el = entry.find("yt:videoId", ATOM_NS)
        title_el = entry.find("atom:title", ATOM_NS)
        published_el = entry.find("atom:published", ATOM_NS)
        description_el = entry.find("media:group/media:description", ATOM_NS)
        if video_id_el is None or not video_id_el.text:
            continue

        video_id = video_id_el.text.strip()
        title = (title_el.text or "").strip() if title_el is not None else video_id
        published_raw = (published_el.text or "").strip() if published_el is not None else ""
        published = published_raw[:10] if len(published_raw) >= 10 else published_raw
        description = (description_el.text or "").strip() if description_el is not None else ""

        entries.append(
            {
                "video_id": video_id,
                "title": title,
                "published": published,
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "description": description,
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
            has_transcript, transcript = fetch_transcript(video_id, entry["url"])
            description = entry.get("description", "")
            if not description:
                description = fetch_description_via_ytdlp(entry["url"])

            new_videos.append(
                {
                    "channel_name": channel_name,
                    "slug": slug,
                    "video_id": video_id,
                    "title": entry["title"],
                    "published": entry["published"],
                    "url": entry["url"],
                    "description": description,
                    "has_transcript": has_transcript,
                    "transcript": transcript,
                }
            )
            seen_ids.add(video_id)

    if new_videos:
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
