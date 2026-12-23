"""Refresh each page's videos.json from its YouTube channel's public feed."""
import datetime
import json
import pathlib
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
import zoneinfo

CHANNELS = {
    "top-score-deals": "UCaHw_q1q79yoYaJkDE4iBAw",
    "trip-bible": "UCS6G-eYAyBZChH4SpUZPHYQ",
    "senior-life-decisions": "UCNcX-BvgagycBR_aao-FN7w",
}
NS = {
    "a": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}
SITE = pathlib.Path(__file__).resolve().parent.parent / "site"
ZONE = zoneinfo.ZoneInfo("America/Denver")
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def read(url, tries=4):
    """YouTube's feeds fail now and then, so try a few times."""
    for left in range(tries - 1, -1, -1):
        try:
            return urllib.request.urlopen(url, timeout=30).read()
        except Exception:
            if not left:
                raise
            time.sleep(10)


def day_of(published, text):
    """The day named in the description ("December 22 deals"), else the upload day."""
    local = datetime.datetime.fromisoformat(published).astimezone(ZONE).date()
    m = re.search(rf"\b({'|'.join(MONTHS)}) (\d{{1,2}}) deals\b", text)
    if m:
        for year in (local.year, local.year - 1, local.year + 1):
            try:
                day = datetime.date(year, MONTHS.index(m[1]) + 1, int(m[2]))
            except ValueError:
                continue
            if abs((day - local).days) < 60:
                return day.isoformat()
    return local.isoformat()


def parse(xml):
    videos = []
    for e in ET.fromstring(xml).findall("a:entry", NS):
        text = e.findtext("media:group/media:description", "", NS)
        published = e.findtext("a:published", "", NS)
        videos.append({
            "id": e.findtext("yt:videoId", "", NS),
            "title": e.findtext("a:title", "", NS),
            "published": published,
            "day": day_of(published, text),
            "short": "/shorts/" in e.find("a:link", NS).get("href", ""),
            "description": text,
        })
    return videos


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower().replace(",", "").replace("'", "").replace("’", "")).strip("-")[:80].strip("-")


def merge(new, old):
    """Keep older videos (the feed holds only the latest 15) and every page address."""
    kept = {v["id"]: v for v in old}
    taken = {v.get("slug") for v in old}
    for v in reversed(new):
        s = kept.get(v["id"], {}).get("slug")
        if not s:
            s = slug(v["title"]) or v["id"].lower()
            if s in taken:
                s += "-" + v["day"]
            if s in taken:
                s += "-" + re.sub(r"[^a-z0-9]", "", v["id"].lower())
            taken.add(s)
        v["slug"] = s
    seen = {v["id"] for v in new}
    return new + [v for v in old if v["id"] not in seen]


def main():
    for page, channel in CHANNELS.items():
        path = SITE / page / "videos.json"
        try:
            url = "https://www.youtube.com/feeds/videos.xml?channel_id=" + channel
            new = parse(read(url))
        except Exception as err:  # keep the current list if YouTube doesn't answer
            print(f"::warning::{page}: feed not read ({err})")
            continue
        old = json.loads(path.read_text())
        videos = merge(new, old)
        if videos != old:
            path.write_text(json.dumps(videos, ensure_ascii=False, indent=2) + "\n")
        print(f"{page}: {len(videos)} videos")


if __name__ == "__main__":
    main()
