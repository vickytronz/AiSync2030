# -*- coding: utf-8 -*-
"""Unified data structures and shared helpers."""
from __future__ import annotations

import hashlib
import html
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_PUNCT_RE = re.compile(r"[^\w\u4e00-\u9fff]+", re.UNICODE)
_STOP = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "as", "at",
    "is", "are", "was", "were", "be", "by", "from", "its", "it", "this", "that",
    "new", "says", "say", "how", "why", "what", "you", "your", "we", "our", "about",
    "after", "before", "into", "over", "up", "more", "than", "not", "but", "has", "have",
}


def clean_text(value: str | None, limit: int = 1200) -> str:
    if not value:
        return ""
    text = html.unescape(value)
    text = _TAG_RE.sub(" ", text)
    text = text.replace("\xa0", " ")
    text = _WS_RE.sub(" ", text).strip()
    return text[:limit]


def parse_date(value: str | None) -> datetime | None:
    """Accept RSS RFC822 / Atom ISO8601 / common CJK date formats."""
    if not value:
        return None
    value = value.strip()
    try:
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        pass
    m = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", value)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),
                            tzinfo=timezone.utc)
        except Exception:
            return None
    return None


def normalize_title(title: str) -> str:
    t = clean_text(title).lower()
    # strip Google News' trailing " - Publisher"
    t = re.sub(r"\s+-\s+[^-]{2,40}$", "", t)
    t = _PUNCT_RE.sub(" ", t)
    return _WS_RE.sub(" ", t).strip()


def title_tokens(title: str) -> set[str]:
    return {w for w in normalize_title(title).split() if len(w) > 2 and w not in _STOP}


def fingerprint(title: str, url: str = "") -> str:
    """Title fingerprint: sorted set of the first 10 meaningful tokens; robust to word order and punctuation."""
    toks = sorted(title_tokens(title))[:10]
    basis = " ".join(toks) if len(toks) >= 3 else (url or title).lower()
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:16]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Item:
    id: str = ""
    title: str = ""
    url: str = ""
    summary: str = ""
    source: str = ""
    source_id: str = ""
    source_type: str = "rss"          # rss / news / hn / arxiv
    authority: float = 0.5
    region: str = "global"
    published: str = ""               # ISO UTC
    collected_at: str = ""
    # populated by the analysis layer
    fp: str = ""
    categories: list[str] = field(default_factory=list)
    category: str = ""
    entities: list[str] = field(default_factory=list)
    signals: list[str] = field(default_factory=list)
    score: float = 0.0
    score_parts: dict[str, float] = field(default_factory=dict)
    engagement: int = 0
    source_count: int = 1
    sources: list[str] = field(default_factory=list)
    urls: list[str] = field(default_factory=list)
    cluster_id: str = ""
    cluster_size: int = 1
    is_new: bool = True
    first_seen: str = ""
    days_tracked: int = 1
    prior_days: list[str] = field(default_factory=list)
    confidence: str = "Medium"
    watch: bool = False
    risk: bool = False
    stream: str = "global"
    pipeline_stage: str = ""
    maturity: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def new_item(**kwargs) -> Item:
    it = Item(collected_at=utcnow().isoformat())
    for k, v in kwargs.items():
        if hasattr(it, k):
            setattr(it, k, v)
    if not it.id:
        it.id = hashlib.sha1((it.title + it.url).encode("utf-8")).hexdigest()[:16]
    if not it.fp:
        it.fp = fingerprint(it.title, it.url)
    if not it.url and it.urls:
        it.url = it.urls[0]
    return it
