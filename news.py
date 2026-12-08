"""Yangiliklar: iqtisodiy kalendar va sarlavhalar (kalit kerak emas)."""
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

import httpx

CALENDAR_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
RSS_URL = "https://news.google.com/rss/search?q=gold+price+OR+XAUUSD+OR+Federal+Reserve+when:1d&hl=en-US&gl=US&ceid=US:en"
_cache = {}

async def _get(url, ttl):
    hit = _cache.get(url)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as c:
        r = await c.get(url, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
    _cache[url] = (time.time(), r.text)
    return r.text

def high_impact_near(events, now, minutes):
    for e in events:
        if e.get("country") != "USD" or e.get("impact") != "High":
            continue
        when = datetime.fromisoformat(e["date"])
        if abs(when - now) <= timedelta(minutes=minutes):
            return e.get("title", "muhim yangilik")
    return None

async def blackout(minutes):
    import json
    events = json.loads(await _get(CALENDAR_URL, 3600))
    return high_impact_near(events, datetime.now(timezone.utc), minutes)

async def headlines(limit=12):
    root = ET.fromstring(await _get(RSS_URL, 600))
    return [i.findtext("title", "") for i in root.iter("item")][:limit]
