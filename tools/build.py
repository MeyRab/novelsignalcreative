"""Build the finished site into _site/ from site/ and each brand's videos.json.

Every video gets its own page (what Google needs to list a video), every day of
Top Score Deals gets a folder and a page, and sitemap.xml lists them all.
"""
import datetime
import html
import json
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "site", ROOT / "_site"
BASE = "https://novelsignalcreative.com/"
BRANDS = {
    "top-score-deals": {"name": "Top Score Deals", "handle": "TopScoreDeals", "days": True},
    "trip-bible": {"name": "Trip Bible", "handle": "TripBible", "days": False},
    "senior-life-decisions": {"name": "Senior Life Decisions", "handle": "SeniorLifeDecisions", "days": False},
}
esc = html.escape


def pretty(day, year=True):
    d = datetime.date.fromisoformat(day)
    return f"{d:%B} {d.day}" + (f", {d.year}" if year else "")


def day_slug(day):
    return pretty(day).lower().replace(",", "").replace(" ", "-")


def details(v):
    """Split a description into ranked products, its deals link and the plain sentences."""
    products, plain, link = [], [], None
    for line in (x.strip() for x in v["description"].splitlines()):
        m = re.match(r"(\d{1,2})\. (.+?)(?: \((.+)\))?$", line)
        if m:
            products.append((int(m[1]), m[2], m[3]))
        elif line.startswith("Direct address:"):
            m = re.search(r"https://\S+", line)
            link = m and m[0]
        elif line and not line.startswith("#") and not line.startswith("Tap @"):
            plain.append(line)
    return sorted(products), plain, link


def thumb(v, big=False):
    name = "oardefault" if v["short"] else "hqdefault"
    return f"https://i.ytimg.com/vi/{v['id']}/{name}.jpg"


def summary(v):
    """Search-result text: the day and the product names."""
    products, plain, _ = details(v)
    text = ", ".join(p[1] for p in products)
    text = f"{pretty(v['day'])}: {text}." if text else " ".join(plain)
    return text if len(text) <= 300 else text[:297].rsplit(" ", 1)[0] + "…"


def card(v, up, tag="h3"):
    products, _, _ = details(v)
    names = " ".join(p[1] for p in products)
    shape = " tall" if v["short"] else ""
    return (f'<li data-find="{esc((v["title"] + " " + names).lower())}"><a class="card" href="{up}{v["slug"]}/">'
            f'<img class="shot{shape}" src="{thumb(v)}" alt="" loading="lazy" width="{270 if v["short"] else 480}" height="{480 if v["short"] else 270}">'
            f'<{tag}>{esc(v["title"])}</{tag}></a></li>')


def grid(videos, up, tag="h3"):
    tall = " tall-grid" if all(v["short"] for v in videos) else ""
    return f'<ul class="videos{tall}">' + "".join(card(v, up, tag) for v in videos) + "</ul>"


def by_day(videos):
    days = {}
    for v in videos:
        days.setdefault(v["day"], []).append(v)
    return sorted(days.items(), reverse=True)


def folders(videos):
    out = []
    for day, vs in by_day(videos):
        peek = "".join(f'<img src="{thumb(v)}" alt="" loading="lazy">' for v in vs[:3])
        n = f"{len(vs)} video" + ("s" if len(vs) != 1 else "")
        out.append(f'<details class="day" id="{day_slug(day)}"><summary><span class="peek">{peek}</span>'
                   f'<span class="front"><strong>{pretty(day, False)}</strong><span>{n}</span></span></summary>'
                   f'<div class="inside">{grid(vs, "", "h3")}<p><a href="{day_slug(day)}/">All deals from {pretty(day)}</a></p></div></details>')
    return ('<label class="find">Find a product<input id="find" type="search" placeholder="AirPods, air fryer, Bose…" autocomplete="off"></label>'
            '<p id="none" hidden>No video mentions that yet.</p><div class="days">' + "".join(out) + "</div>")


def ld(*items):
    data = json.dumps({"@context": "https://schema.org", "@graph": list(items)}, ensure_ascii=False)
    return '<script type="application/ld+json">' + data.replace("<", "\\u003c") + "</script>"


def crumbs(*steps):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(steps)]}


def video_ld(v, url):
    return {"@type": "VideoObject", "name": v["title"], "description": summary(v), "url": url,
            "thumbnailUrl": [thumb(v), f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg"],
            "uploadDate": v["published"], "embedUrl": f"https://www.youtube.com/embed/{v['id']}"}


def meta(title, desc, url, image, kind="website"):
    return (f'<link rel="canonical" href="{url}">\n<meta property="og:type" content="{kind}">\n'
            f'<meta property="og:title" content="{esc(title)}">\n<meta property="og:description" content="{esc(desc)}">\n'
            f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{image}">\n'
            '<meta name="twitter:card" content="summary_large_image">\n')


def shell(brand, title, desc, head, main):
    """A sub-page that borrows the brand page's fonts, colours, header and footer."""
    page = (SRC / brand / "index.html").read_text()
    top, rest = page.split("<main>")
    foot = re.sub(r"<script.*?</script>\n?", "", rest.split("</main>")[1], flags=re.S)
    top = re.sub(r"<title>.*?</title>", lambda _: f"<title>{esc(title)}</title>", top)
    top = re.sub(r'<meta name="description" content=".*?">', lambda _: f'<meta name="description" content="{esc(desc)}">', top)
    top = top.replace("../assets/", "../../assets/").replace("</head>", head + "</head>")
    top = re.sub(r'<span class="name">(.*?)</span>', r'<a class="name" href="../">\1</a>', top)
    return top + "<main>" + main + "</main>" + foot


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(SRC, OUT, ignore=shutil.ignore_patterns("videos.json"))
    urls = [(BASE, None, None)]
    home = (SRC / "index.html").read_text()
    title = re.search("<title>(.*?)</title>", home)[1]
    desc = re.search('<meta name="description" content="(.*?)">', home)[1]
    site_ld = ld({"@type": "Organization", "name": "Novel Signal Creative", "url": BASE,
                  "sameAs": [f"https://www.youtube.com/@{b['handle']}" for b in BRANDS.values()]},
                 {"@type": "WebSite", "name": "Novel Signal Creative", "url": BASE})
    write(OUT / "index.html", home.replace("</head>", meta(title, html.unescape(desc), BASE, BASE + "assets/share-home.png") + site_ld + "\n</head>"))

    for brand, b in BRANDS.items():
        videos = json.loads((SRC / brand / "videos.json").read_text())
        root, name = BASE + brand + "/", b["name"]
        page = (SRC / brand / "index.html").read_text()
        title = html.unescape(re.search("<title>(.*?)</title>", page)[1])
        desc = html.unescape(re.search('<meta name="description" content="(.*?)">', page)[1])
        head = meta(title, desc, root, f"{BASE}assets/share-{brand}.png")
        head += ld({"@type": "CollectionPage", "name": title, "description": desc, "url": root,
                    "mainEntity": {"@type": "ItemList", "itemListElement": [
                        {"@type": "ListItem", "position": i + 1, "url": f"{root}{v['slug']}/"} for i, v in enumerate(videos)]}})
        if videos:
            inner = folders(videos) if b["days"] else grid(videos, "")
            page = re.sub(r"<!--videos-->.*?<!--/videos-->", lambda _: inner, page, flags=re.S)
        write(OUT / brand / "index.html", page.replace("</head>", head + "\n</head>"))
        urls.append((root, videos[0]["day"] if videos else None, None))

        for v in videos:
            url = f"{root}{v['slug']}/"
            products, plain, link = details(v)
            day = f'<a href="../{day_slug(v["day"])}/">{pretty(v["day"])}</a>' if b["days"] else pretty(v["day"])
            body = f"<p>{esc(plain[0])}</p>" if plain else ""
            if products:
                body += '<h2>What’s in the video</h2><ol class="picks">' + "".join(
                    f"<li value={n}><strong>{esc(p)}</strong>{f'<span>Good to know: {esc(note)}</span>' if note else ''}</li>"
                    for n, p, note in products) + "</ol>"
            if link:
                body += f'<a class="btn" href="{esc(link)}">See where to buy</a>'
            body += "".join(f'<p class="fine">{esc(p)}</p>' for p in plain[1:])
            more = [x for x in videos if x["id"] != v["id"] and (not b["days"] or x["day"] == v["day"])][:6]
            more = more or [x for x in videos if x["id"] != v["id"]][:6]
            extra = f'<section class="band alt"><div class="in"><h2>More videos</h2>{grid(more, "../")}</div></section>' if more else ""
            shape = " tall" if v["short"] else ""
            main_html = (f'<article class="band"><div class="in watch{shape}"><div class="player"><iframe src="https://www.youtube.com/embed/{v["id"]}?rel=0" '
                         f'title="{esc(v["title"])}" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>'
                         f'<div><p class="when">{day}</p><h1>{esc(v["title"])}</h1>{body}</div></div></article>{extra}')
            items = [video_ld(v, url), crumbs((name, root), (v["title"], url))]
            if products:
                items.append({"@type": "ItemList", "name": v["title"], "itemListElement": [
                    {"@type": "ListItem", "position": n, "name": p} for n, p, _ in products]})
            head = meta(v["title"], summary(v), url, f"https://i.ytimg.com/vi/{v['id']}/maxresdefault.jpg", "video.other") + ld(*items) + "\n"
            write(OUT / brand / v["slug"] / "index.html", shell(brand, f"{v['title']} | {name}", summary(v), head, main_html))
            urls.append((url, v["day"], v))

        for day, vs in by_day(videos) if b["days"] else []:
            url, label = f"{root}{day_slug(day)}/", f"Deals for {pretty(day)}"
            names = list(dict.fromkeys(p[1] for v in vs for p in details(v)[0]))
            desc = f"{len(vs)} video{'s' if len(vs) != 1 else ''} of deals from {pretty(day)}: " + ", ".join(names)
            desc = desc if len(desc) <= 300 else desc[:297].rsplit(",", 1)[0] + " and more."
            main_html = (f'<section class="band"><div class="in"><h1>{label}</h1><p class="lead">Every video from the day, with the products each one ranks.</p>{grid(vs, "../", "h2")}</div></section>')
            if names:
                main_html += '<section class="band alt"><div class="in"><h2>Products in these videos</h2><ul class="names">' + "".join(
                    f'<li><a href="../{v["slug"]}/">{esc(p[1])}</a></li>' for v in vs for p in details(v)[0]) + "</ul></div></section>"
            head = meta(label, desc, url, f"{BASE}assets/share-{brand}.png") + ld(crumbs((name, root), (label, url))) + "\n"
            write(OUT / brand / day_slug(day) / "index.html", shell(brand, f"{label} | {name}", desc, head, main_html))
            urls.append((url, day, None))

    rows = []
    for url, day, v in urls:
        row = f"<url><loc>{url}</loc>" + (f"<lastmod>{day}</lastmod>" if day else "")
        if v:
            row += (f"<video:video><video:thumbnail_loc>{thumb(v)}</video:thumbnail_loc><video:title>{esc(v['title'])}</video:title>"
                    f"<video:description>{esc(summary(v))}</video:description><video:player_loc>https://www.youtube.com/embed/{v['id']}</video:player_loc>"
                    f"<video:publication_date>{v['published']}</video:publication_date></video:video>")
        rows.append(row + "</url>")
    write(OUT / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n' + "\n".join(rows) + "\n</urlset>\n")
    write(OUT / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")
    print(f"{len(urls)} pages")


if __name__ == "__main__":
    main()
