#!/usr/bin/env python3
"""Build index.json from Markdown summaries under summaries/ and channels.json."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CHANNELS_PATH = ROOT / "channels.json"
SUMMARIES_DIR = ROOT / "summaries"
INDEX_PATH = ROOT / "index.json"

H1_RE = re.compile(r"^#\s+(.+?)\s*$")
META_CHANNEL_RE = re.compile(r"^-\s+\*\*Kênh\*\*:\s*(.+?)\s*$")
META_DATE_RE = re.compile(r"^-\s+\*\*Ngày đăng\*\*:\s*(\d{4}-\d{2}-\d{2})\s*$")
META_URL_RE = re.compile(r"^-\s+\*\*Link video gốc\*\*:\s*(https?://\S+)\s*$")
FILENAME_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-(.+)$")
YT_ID_PATTERNS = (
    re.compile(r"[?&]v=([A-Za-z0-9_-]{11})"),
    re.compile(r"youtu\.be/([A-Za-z0-9_-]{11})"),
    re.compile(r"youtube\.com/shorts/([A-Za-z0-9_-]{11})"),
)

MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
MD_CODE_RE = re.compile(r"`([^`]+)`")
MD_BOLD_ITALIC_RE = re.compile(r"(\*\*|__|\*|_)")
MD_HEADING_PREFIX_RE = re.compile(r"^#{1,6}\s+", re.MULTILINE)
MD_QUOTE_PREFIX_RE = re.compile(r"^>\s*", re.MULTILINE)
MD_LIST_PREFIX_RE = re.compile(r"^\s*[-*+]\s+", re.MULTILINE)
RAW_URL_RE = re.compile(r"https?://\S+")


def load_channels() -> list[dict[str, Any]]:
    if not CHANNELS_PATH.exists():
        return []
    raw = CHANNELS_PATH.read_text(encoding="utf-8").strip()
    if not raw:
        return []
    data = json.loads(raw)
    return data if isinstance(data, list) else []


def extract_video_id(url: str) -> str:
    for pattern in YT_ID_PATTERNS:
        match = pattern.search(url)
        if match:
            return match.group(1)
    return ""


def strip_markdown(text: str) -> str:
    cleaned = MD_LINK_RE.sub(r"\1", text)
    cleaned = MD_CODE_RE.sub(r"\1", cleaned)
    cleaned = MD_HEADING_PREFIX_RE.sub("", cleaned)
    cleaned = MD_QUOTE_PREFIX_RE.sub("", cleaned)
    cleaned = MD_LIST_PREFIX_RE.sub("", cleaned)
    cleaned = MD_BOLD_ITALIC_RE.sub("", cleaned)
    cleaned = " ".join(cleaned.split())
    return cleaned.strip()


def truncate_text(text: str, max_len: int = 210) -> str:
    if len(text) <= max_len:
        return text
    cut = text[:max_len].rsplit(" ", 1)[0].rstrip(" ,.;:-–—")
    return f"{cut}…"


def extract_excerpt(lines: list[str]) -> str:
    # 1. Look for an intro paragraph before the first H2 heading
    intro_parts: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if intro_parts:
                break
            continue
        if stripped.startswith("## "):
            break
        if (
            stripped.startswith("# ")
            or stripped.startswith(">")
            or META_CHANNEL_RE.match(stripped)
            or META_DATE_RE.match(stripped)
            or META_URL_RE.match(stripped)
        ):
            continue
        intro_parts.append(stripped)

    if intro_parts:
        raw_intro = " ".join(intro_parts)
        cleaned = strip_markdown(raw_intro)
        # Remove trailing parenthetical source link if present
        cleaned = re.sub(r"\([^)]*https?://[^)]*\)", "", cleaned)
        cleaned = RAW_URL_RE.sub("", cleaned)
        cleaned = " ".join(cleaned.split()).strip(" .")
        if cleaned:
            return truncate_text(cleaned)

    # 2. Fallback: look for bullets under "## Tóm tắt nhanh" or first H2 section
    in_section = False
    bullets: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            if bullets:
                break
            in_section = True
            continue
        if in_section:
            if stripped.startswith("### "):
                if bullets:
                    break
                continue
            if stripped.startswith("- ") or stripped.startswith("* "):
                item = strip_markdown(stripped[2:])
                if item and "chưa có phụ đề/transcript" not in item.lower():
                    bullets.append(item)
                if len(bullets) >= 2:
                    break
            elif stripped and not stripped.startswith(">"):
                bullets.append(strip_markdown(stripped))
                break

    if bullets:
        return truncate_text(" ".join(bullets))

    return ""


def detect_has_transcript(content: str) -> bool:
    lowered = content.lower()
    no_transcript_markers = (
        "has_transcript: false",
        "chưa có phụ đề/transcript",
        "chưa có transcript/phụ đề",
        "nguồn tóm tắt: metadata",
    )
    return not any(marker in lowered for marker in no_transcript_markers)


def parse_summary_file(md_path: Path, channel_map: dict[str, str]) -> dict[str, Any]:
    content = md_path.read_text(encoding="utf-8")
    lines = content.splitlines()

    slug = md_path.parent.name
    stem = md_path.stem
    rel_path = md_path.relative_to(ROOT).as_posix()

    title = ""
    channel_name = channel_map.get(slug, slug)
    published = ""
    url = ""

    fn_match = FILENAME_DATE_RE.match(stem)
    if fn_match:
        published = fn_match.group(1)
        fallback_title = fn_match.group(2).replace("-", " ").strip().capitalize()
    else:
        fallback_title = stem.replace("-", " ").strip().capitalize()

    for line in lines[:25]:
        stripped = line.strip()
        if not title:
            m = H1_RE.match(stripped)
            if m:
                title = m.group(1).strip()
                continue
        m_ch = META_CHANNEL_RE.match(stripped)
        if m_ch:
            channel_name = m_ch.group(1).strip()
            continue
        m_dt = META_DATE_RE.match(stripped)
        if m_dt:
            published = m_dt.group(1).strip()
            continue
        m_url = META_URL_RE.match(stripped)
        if m_url:
            url = m_url.group(1).strip()
            continue

    if not title:
        title = fallback_title

    video_id = extract_video_id(url)
    excerpt = extract_excerpt(lines)
    has_transcript = detect_has_transcript(content)

    # Clean plain-text content for fast client-side full-text search
    search_text = strip_markdown(RAW_URL_RE.sub("", content))

    return {
        "id": f"{slug}/{stem}",
        "video_id": video_id,
        "title": title,
        "channel_name": channel_name,
        "slug": slug,
        "published": published,
        "url": url,
        "summary_path": rel_path,
        "excerpt": excerpt,
        "has_transcript": has_transcript,
        "search_text": search_text,
    }


def build_index() -> dict[str, Any]:
    configured_channels = load_channels()
    channel_map: dict[str, str] = {}
    channel_order: list[str] = []

    for ch in configured_channels:
        if not isinstance(ch, dict):
            continue
        slug = str(ch.get("slug", "")).strip()
        name = str(ch.get("name", "")).strip()
        if slug:
            channel_map[slug] = name or slug
            if slug not in channel_order:
                channel_order.append(slug)

    videos: list[dict[str, Any]] = []
    counts: dict[str, int] = {}

    if SUMMARIES_DIR.exists():
        for md_path in sorted(SUMMARIES_DIR.glob("*/*.md")):
            if md_path.name.startswith("."):
                continue
            item = parse_summary_file(md_path, channel_map)
            videos.append(item)
            slug = item["slug"]
            counts[slug] = counts.get(slug, 0) + 1
            if slug not in channel_map:
                channel_map[slug] = item["channel_name"]
                channel_order.append(slug)

    # Sort newest first, tie-break by id descending
    videos.sort(key=lambda v: (v.get("published", ""), v.get("id", "")), reverse=True)

    channels_out = [
        {
            "name": channel_map[slug],
            "slug": slug,
            "count": counts.get(slug, 0),
        }
        for slug in channel_order
    ]

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total": len(videos),
        "channels": channels_out,
        "videos": videos,
    }


def main() -> int:
    new_data = build_index()

    # Keep index.json idempotent if content (other than generated_at) hasn't changed
    if INDEX_PATH.exists():
        try:
            existing = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
            if (
                existing.get("total") == new_data["total"]
                and existing.get("channels") == new_data["channels"]
                and existing.get("videos") == new_data["videos"]
            ):
                print(
                    f"[ok] {INDEX_PATH.name} is already up to date "
                    f"({new_data['total']} videos across {len(new_data['channels'])} channels)."
                )
                return 0
        except (json.JSONDecodeError, OSError):
            pass

    INDEX_PATH.write_text(
        json.dumps(new_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"[ok] Wrote {INDEX_PATH.name} with {new_data['total']} video(s) "
        f"across {len(new_data['channels'])} channel(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
