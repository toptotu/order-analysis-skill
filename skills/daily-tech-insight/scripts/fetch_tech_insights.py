#!/usr/bin/env python3
"""Fetch daily multi-source signals for configured technology topics."""

from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Tuple

SECURITY_HINTS = [
    "security",
    "cyber",
    "attack",
    "threat",
    "malware",
    "ransomware",
    "vulnerability",
    "breach",
    "phishing",
    "安全",
    "攻击",
    "威胁",
    "漏洞",
    "入侵",
    "勒索",
]


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def to_iso(value: Optional[dt.datetime]) -> str:
    if value is None:
        return ""
    return value.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat()


def parse_datetime(raw: str) -> Optional[dt.datetime]:
    if not raw:
        return None

    cleaned = raw.strip()
    try:
        parsed = email.utils.parsedate_to_datetime(cleaned)
        if parsed is not None:
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt.timezone.utc)
            return parsed.astimezone(dt.timezone.utc)
    except (TypeError, ValueError):
        pass

    # Normalize common ISO 8601 variants.
    normalized = cleaned.replace("Z", "+00:00")
    try:
        parsed = dt.datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except ValueError:
        return None


def is_recent(published_at: Optional[dt.datetime], days: int) -> bool:
    if published_at is None:
        return True
    threshold = now_utc() - dt.timedelta(days=days)
    return published_at >= threshold


def text_or_empty(element: Optional[ET.Element]) -> str:
    if element is None or element.text is None:
        return ""
    return re.sub(r"\s+", " ", element.text).strip()


def http_get(url: str, timeout: int) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) tech-insight-bot/1.0",
            "Accept": "application/xml,text/xml,application/atom+xml,text/plain;q=0.8,*/*;q=0.5",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        content_type = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(content_type, errors="replace")


def parse_rss(xml_text: str, source: str, limit: int, days: int) -> List[Dict[str, str]]:
    root = ET.fromstring(xml_text)
    items: List[Dict[str, str]] = []

    # RSS feeds: <rss><channel><item>
    for item in root.findall(".//item"):
        title = text_or_empty(item.find("title"))
        link = text_or_empty(item.find("link"))
        summary = text_or_empty(item.find("description"))
        published_raw = text_or_empty(item.find("pubDate"))
        published_at = parse_datetime(published_raw)
        if not title or not link:
            continue
        if not is_recent(published_at, days):
            continue
        items.append(
            {
                "source": source,
                "title": title,
                "url": link,
                "summary": summary,
                "published_at": to_iso(published_at),
            }
        )
        if len(items) >= limit:
            return items

    # Atom feeds: <feed><entry>
    atom_ns = {"atom": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//atom:entry", atom_ns):
        title = text_or_empty(entry.find("atom:title", atom_ns))
        summary = text_or_empty(entry.find("atom:summary", atom_ns))

        link = ""
        link_node = entry.find("atom:link", atom_ns)
        if link_node is not None:
            link = link_node.attrib.get("href", "").strip()

        published_raw = text_or_empty(entry.find("atom:published", atom_ns)) or text_or_empty(
            entry.find("atom:updated", atom_ns)
        )
        published_at = parse_datetime(published_raw)

        if not title or not link:
            continue
        if not is_recent(published_at, days):
            continue
        items.append(
            {
                "source": source,
                "title": title,
                "url": link,
                "summary": summary,
                "published_at": to_iso(published_at),
            }
        )
        if len(items) >= limit:
            return items

    return items


def parse_arxiv(atom_text: str, limit: int, days: int) -> List[Dict[str, str]]:
    root = ET.fromstring(atom_text)
    atom_ns = {"atom": "http://www.w3.org/2005/Atom"}
    items: List[Dict[str, str]] = []

    for entry in root.findall("atom:entry", atom_ns):
        title = text_or_empty(entry.find("atom:title", atom_ns))
        summary = text_or_empty(entry.find("atom:summary", atom_ns))
        link = ""
        for link_node in entry.findall("atom:link", atom_ns):
            href = link_node.attrib.get("href", "").strip()
            rel = link_node.attrib.get("rel", "alternate")
            if href and rel == "alternate":
                link = href
                break

        published_raw = text_or_empty(entry.find("atom:published", atom_ns)) or text_or_empty(
            entry.find("atom:updated", atom_ns)
        )
        published_at = parse_datetime(published_raw)
        if not title or not link:
            continue
        if not is_recent(published_at, days):
            continue
        items.append(
            {
                "source": "arxiv",
                "title": title,
                "url": link,
                "summary": summary,
                "published_at": to_iso(published_at),
            }
        )
        if len(items) >= limit:
            break

    return items


def dedupe_by_title_and_url(items: List[Dict[str, str]]) -> List[Dict[str, str]]:
    seen = set()
    unique: List[Dict[str, str]] = []
    for item in items:
        key = (item.get("title", "").lower(), item.get("url", ""))
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def tokenize_query(query: str) -> List[str]:
    # Keep both alnum words and CJK chunks.
    tokens = re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]+", query.lower())
    cleaned = [token for token in tokens if len(token) >= 2]
    return cleaned


def required_token_hits(token_count: int, relaxed: bool) -> int:
    if token_count <= 2:
        return 1
    if relaxed:
        return 1
    if token_count <= 5:
        return 2
    return 3


def filter_by_relevance(items: List[Dict[str, str]], query: str, relaxed: bool = False) -> List[Dict[str, str]]:
    tokens = tokenize_query(query)
    if not tokens:
        return items
    threshold = required_token_hits(len(tokens), relaxed=relaxed)
    query_has_security_hint = any(hint in query.lower() for hint in SECURITY_HINTS)
    filtered: List[Dict[str, str]] = []
    for item in items:
        corpus = f"{item.get('title', '')} {item.get('summary', '')}".lower()
        hits = sum(1 for token in tokens if token in corpus)
        if hits < threshold:
            continue
        if query_has_security_hint and not any(hint in corpus for hint in SECURITY_HINTS):
            continue
        if hits >= threshold:
            filtered.append(item)
    return filtered


def fetch_google_news(query: str, days: int, limit: int, timeout: int) -> List[Dict[str, str]]:
    encoded = urllib.parse.quote_plus(f"{query} when:{days}d")
    url = f"https://news.google.com/rss/search?q={encoded}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans"
    first_pass = parse_rss(http_get(url, timeout), "google_news", limit, days)
    if first_pass:
        return first_pass
    # Fallback without "when" for regions where date constrained RSS is sparse.
    fallback_url = f"https://news.google.com/rss/search?q={urllib.parse.quote_plus(query)}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans"
    return parse_rss(http_get(fallback_url, timeout), "google_news", limit, days)


def fetch_bing_news(query: str, days: int, limit: int, timeout: int) -> List[Dict[str, str]]:
    encoded = urllib.parse.quote_plus(query)
    url = f"https://www.bing.com/news/search?q={encoded}&format=rss"
    return parse_rss(http_get(url, timeout), "bing_news", limit, days)


def fetch_arxiv(query: str, days: int, limit: int, timeout: int) -> List[Dict[str, str]]:
    encoded = urllib.parse.quote_plus(query)
    # Request extra records because date filter is applied locally.
    max_results = max(limit * 3, 20)
    url = (
        "https://export.arxiv.org/api/query"
        f"?search_query=all:{encoded}&start=0&max_results={max_results}"
        "&sortBy=submittedDate&sortOrder=descending"
    )
    return parse_arxiv(http_get(url, timeout), limit, days)


def load_topics(path: str) -> List[Tuple[str, str]]:
    topics: List[Tuple[str, str]] = []
    with open(path, "r", encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if "|" in line:
                topic, query = line.split("|", 1)
                topic = topic.strip()
                query = query.strip() or topic
            else:
                topic = line
                query = line
            if topic:
                topics.append((topic, query))
    return topics


def collect_topic(topic: str, query: str, days: int, max_news: int, max_papers: int, timeout: int) -> Dict[str, object]:
    sources: Dict[str, List[Dict[str, str]]] = {"google_news": [], "bing_news": [], "arxiv": []}
    errors: List[str] = []

    fetch_jobs = [
        ("google_news", lambda: fetch_google_news(query, days, max_news, timeout)),
        ("bing_news", lambda: fetch_bing_news(query, days, max_news, timeout)),
        ("arxiv", lambda: fetch_arxiv(query, days, max_papers, timeout)),
    ]

    for name, fn in fetch_jobs:
        try:
            raw_items = fn()
            strict_items = filter_by_relevance(raw_items, query, relaxed=False)
            sources[name] = strict_items if strict_items else filter_by_relevance(raw_items, query, relaxed=True)
        except Exception as exc:  # pragma: no cover - network failures are runtime dependent.
            errors.append(f"{name}: {exc}")

    merged = dedupe_by_title_and_url(
        sorted(
            [item for values in sources.values() for item in values],
            key=lambda entry: entry.get("published_at", ""),
            reverse=True,
        )
    )

    return {
        "topic": topic,
        "query": query,
        "signals": sources,
        "merged_timeline": merged,
        "stats": {
            "google_news": len(sources["google_news"]),
            "bing_news": len(sources["bing_news"]),
            "arxiv": len(sources["arxiv"]),
            "merged_timeline": len(merged),
        },
        "errors": errors,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Collect daily technology insights from public sources.")
    parser.add_argument("--topics-file", required=True, help="Path to topics configuration file.")
    parser.add_argument("--output", required=True, help="Path to output JSON file.")
    parser.add_argument("--days", type=int, default=1, help="Lookback window in days.")
    parser.add_argument("--max-news", type=int, default=10, help="Max items per news source.")
    parser.add_argument("--max-papers", type=int, default=5, help="Max arXiv papers per topic.")
    parser.add_argument("--timeout", type=int, default=20, help="HTTP timeout in seconds.")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    topics = load_topics(args.topics_file)
    if not topics:
        print("No topics found. Please add at least one topic in topics file.", file=sys.stderr)
        return 1

    results = []
    for topic, query in topics:
        results.append(
            collect_topic(
                topic=topic,
                query=query,
                days=max(1, args.days),
                max_news=max(1, args.max_news),
                max_papers=max(1, args.max_papers),
                timeout=max(5, args.timeout),
            )
        )

    payload = {
        "generated_at": to_iso(now_utc()),
        "lookback_days": max(1, args.days),
        "topics_file": args.topics_file,
        "topics_count": len(topics),
        "results": results,
    }

    with open(args.output, "w", encoding="utf-8") as output_file:
        json.dump(payload, output_file, ensure_ascii=False, indent=2)
        output_file.write("\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
