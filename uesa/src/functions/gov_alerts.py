"""
uESA — Government Alert Feed Functions

`check_gov_web_updates(population)` fetches the latest emergency alerts and news
from official / trusted government and international sources for the given
population, returning a structured summary the LLM can interpret.

Sources:
  israel    — Pikud HaOref (Home Front Command) open alert API
  iran      — IRNA (Islamic Republic News Agency) RSS
  universal — UN OCHA ReliefWeb RSS + WHO Emergencies RSS

Designed to be resilient: every sub-section is wrapped in a try/except so that
a single unavailable source never crashes the tool; it returns partial data
with a note about which sources were unreachable.
"""

import json
import time
from typing import Any
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError


# ── Request helpers ────────────────────────────────────────────────────────────

_TIMEOUT_S = 8  # seconds per HTTP request
_HEADERS = {
    "User-Agent": (
        "uESA/1.0 (Universal Emergency Shelter Agent; "
        "Kaggle Gemma-4-Good Hackathon; educational/humanitarian use)"
    )
}


def _fetch(url: str, *, timeout: int = _TIMEOUT_S) -> bytes:
    """Minimal, dependency-free HTTP GET. Raises URLError / HTTPError on failure."""
    req = Request(url, headers=_HEADERS)
    with urlopen(req, timeout=timeout) as resp:  # noqa: S310 — URLs are hardcoded
        return resp.read()


def _parse_rss_items(xml_bytes: bytes, max_items: int = 5) -> list[dict]:
    """
    Extract <item> blocks from an RSS/Atom feed.
    Returns a list of dicts with keys: title, link, description, pubDate.
    Uses only the standard library — no lxml / feedparser dependency.
    """
    import re

    text = xml_bytes.decode("utf-8", errors="replace")

    def _tag(tag: str, content: str) -> str:
        m = re.search(rf"<{tag}[^>]*>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</{tag}>",
                      content, re.S)
        return m.group(1).strip() if m else ""

    items = []
    for block in re.findall(r"<item[^>]*>(.*?)</item>", text, re.S)[:max_items]:
        items.append({
            "title": _tag("title", block),
            "link": _tag("link", block),
            "description": _tag("description", block)[:300],
            "pubDate": _tag("pubDate", block),
        })
    return items


# ── Israel — Pikud HaOref ─────────────────────────────────────────────────────

def _fetch_israel_alerts() -> dict[str, Any]:
    """
    Queries the Pikud HaOref (Home Front Command) public alert API.

    The API exposes two endpoints:
      /WarningMessages/alert/alerts.json  — active alerts (empty list when quiet)
      /WarningMessages/History/AlertsHistory.json — recent alert history

    Both endpoints return JSON without authentication.
    Reference: https://www.oref.org.il
    """
    result: dict[str, Any] = {"source": "Pikud HaOref (Israel Home Front Command)"}

    # Active alerts
    try:
        active_url = "https://www.oref.org.il/WarningMessages/alert/alerts.json"
        raw = _fetch(active_url)
        # The endpoint returns either an empty body or a JSON array of alert objects
        text = raw.decode("utf-8-sig", errors="replace").strip()
        if text:
            alerts = json.loads(text)
            result["active_alerts"] = alerts if isinstance(alerts, list) else []
        else:
            result["active_alerts"] = []
        result["active_alert_count"] = len(result["active_alerts"])
    except (URLError, HTTPError, json.JSONDecodeError) as exc:
        result["active_alerts"] = []
        result["active_alert_error"] = str(exc)

    # Alert history (last 24h)
    try:
        history_url = (
            "https://www.oref.org.il/WarningMessages/History/AlertsHistory.json"
        )
        raw = _fetch(history_url)
        text = raw.decode("utf-8-sig", errors="replace").strip()
        if text:
            history = json.loads(text)
            # Keep only the most recent 5 entries
            if isinstance(history, list):
                result["recent_history"] = history[:5]
            else:
                result["recent_history"] = []
        else:
            result["recent_history"] = []
    except (URLError, HTTPError, json.JSONDecodeError) as exc:
        result["recent_history"] = []
        result["history_error"] = str(exc)

    return result


# ── Iran — IRNA RSS ───────────────────────────────────────────────────────────

def _fetch_iran_alerts() -> dict[str, Any]:
    """
    Queries the IRNA (Islamic Republic News Agency) English RSS feed for
    emergency / civil-defence related news.

    IRNA does not expose a dedicated emergency-alert API; the RSS feed
    is the closest publicly available structured source.
    Reference: https://en.irna.ir/rss.xml
    """
    result: dict[str, Any] = {
        "source": "IRNA — Islamic Republic News Agency (English RSS)"
    }

    irna_feeds = [
        ("general_news", "https://en.irna.ir/rss.xml"),
    ]

    for feed_key, url in irna_feeds:
        try:
            raw = _fetch(url)
            items = _parse_rss_items(raw, max_items=5)
            result[feed_key] = items
        except (URLError, HTTPError) as exc:
            result[feed_key] = []
            result[f"{feed_key}_error"] = str(exc)

    # IRIB (Islamic Republic of Iran Broadcasting) is a secondary source
    try:
        irib_url = "https://en.irna.ir/rss.xml"
        raw = _fetch(irib_url)
        result["irib_items"] = _parse_rss_items(raw, max_items=3)
    except (URLError, HTTPError):
        result["irib_items"] = []

    return result


# ── Universal — UN OCHA / WHO ─────────────────────────────────────────────────

def _fetch_universal_alerts() -> dict[str, Any]:
    """
    Queries publicly accessible RSS/JSON feeds from:
      - UN OCHA ReliefWeb (global humanitarian situation reports)
      - WHO Emergencies (disease outbreaks / health crises)

    These feeds cover natural disasters, armed conflicts, epidemics, and
    large-scale emergency events worldwide.
    """
    result: dict[str, Any] = {
        "source": "UN OCHA ReliefWeb + WHO Emergencies"
    }

    # ReliefWeb — latest emergencies (JSON API, no key required)
    try:
        rw_url = (
            "https://api.reliefweb.int/v1/disasters"
            "?appname=uesa-hackathon"
            "&fields[include][]=name&fields[include][]=date&fields[include][]=status"
            "&filter[field]=status&filter[value][]=current"
            "&sort[]=date.created:desc&limit=5"
        )
        raw = _fetch(rw_url)
        data = json.loads(raw.decode("utf-8", errors="replace"))
        items = data.get("data", [])
        result["active_disasters"] = [
            {
                "name": it.get("fields", {}).get("name", ""),
                "date": it.get("fields", {}).get("date", {}).get("created", ""),
                "status": it.get("fields", {}).get("status", ""),
            }
            for it in items
        ]
    except (URLError, HTTPError, json.JSONDecodeError) as exc:
        result["active_disasters"] = []
        result["reliefweb_error"] = str(exc)

    # WHO Disease Outbreak News RSS
    try:
        who_url = "https://www.who.int/rss-feeds/news-english.xml"
        raw = _fetch(who_url)
        result["who_news"] = _parse_rss_items(raw, max_items=3)
    except (URLError, HTTPError) as exc:
        result["who_news"] = []
        result["who_error"] = str(exc)

    return result


# ── Public tool function ───────────────────────────────────────────────────────

def check_gov_web_updates(population: str) -> dict[str, Any]:
    """
    Fetch the latest emergency alerts and government information for the
    given population from official online sources.

    Args:
        population: One of 'israel', 'iran', or 'universal'.

    Returns:
        A dict with keys:
          - population: the population queried
          - timestamp: ISO-8601 UTC time of the query
          - data: source-specific alert / news items
          - status: 'ok' | 'partial' | 'offline'
    """
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    fetchers = {
        "israel": _fetch_israel_alerts,
        "iran": _fetch_iran_alerts,
        "universal": _fetch_universal_alerts,
    }

    fetcher = fetchers.get(population.lower(), _fetch_universal_alerts)

    try:
        data = fetcher()
        # Determine status from whether any error keys are present
        has_errors = any(k.endswith("_error") for k in data)
        status = "partial" if has_errors else "ok"
    except Exception as exc:  # noqa: BLE001
        data = {"error": str(exc)}
        status = "offline"

    return {
        "population": population,
        "timestamp": timestamp,
        "status": status,
        "data": data,
    }
