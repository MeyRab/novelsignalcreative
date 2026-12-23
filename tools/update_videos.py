"""Refresh each page's videos.json from its YouTube channel's public feed."""
import json
import pathlib
import time
import urllib.request
import xml.etree.ElementTree as ET

CHANNELS = {
    "top-score-deals": "UCaHw_q1q79yoYaJkDE4iBAw",
    "trip-bible": "UCS6G-eYAyBZChH4SpUZPHYQ",
    "senior-life-decisions": "UCNcX-BvgagycBR_aao-FN7w",
}
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
SITE = pathlib.Path(__file__).resolve().parent.parent / "site"


def read(url, tries=4):
    """YouTube's feeds fail now and then, so try a few times."""
    for left in range(tries - 1, -1, -1):
        try:
            return urllib.request.urlopen(url, timeout=30).read()
        except Exception:
            if not left:
                raise
            time.sleep(10)


def parse(xml):
    return [
        {"id": e.findtext("yt:videoId", "", NS), "title": e.findtext("a:title", "", NS)}
        for e in ET.fromstring(xml).findall("a:entry", NS)
    ]


def merge(new, old):
    """The feed holds only the latest 15 videos, so older ones are kept."""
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
