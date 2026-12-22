"""Build the Women in INK static site from data/shops.json into site/."""
import json, re, math, datetime, pathlib, collections
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "site"
DATA = ROOT / "data" / "shops.json"
STATES = [("CT", "Connecticut"), ("ME", "Maine"), ("MA", "Massachusetts"),
          ("NH", "New Hampshire"), ("NJ", "New Jersey"), ("NY", "New York"),
          ("RI", "Rhode Island"), ("VT", "Vermont"), ("GA", "Georgia"), ("PA", "Pennsylvania"), ("TX", "Texas"),
          ("MD", "Maryland"), ("DE", "Delaware"),
          ("VA", "Virginia"), ("NC", "North Carolina"), ("SC", "South Carolina"),
          ("FL", "Florida"), ("AL", "Alabama"), ("AZ", "Arizona"), ("CA", "California"), ("AK", "Alaska"), ("OH", "Ohio"),
          ("ENG", "England"), ("SCT", "Scotland"), ("WLS", "Wales"), ("NIR", "Northern Ireland")]
UK_CODES = {"ENG", "SCT", "WLS", "NIR"}
REGIONS = [
    {"key": "us", "tab": "US", "href": "/", "path": "/", "file": "index.html", "lang": "en",
     "title": "Women Owned Tattoo Shops in the US | Women in INK",
     "h1": "Women owned tattoo shops in the US",
     "lede": "Find a women owned tattoo shop near you in New England, New York, New Jersey, Pennsylvania, Delaware, Maryland, Virginia, North Carolina, South Carolina, Georgia, Florida, Alabama, Texas, Arizona, California, Alaska and Ohio. See their work, catch their flash days and book your next tattoo.",
     "area_long": "the US (New England, New York, New Jersey, Pennsylvania, Delaware, Maryland, Virginia, North Carolina, South Carolina, Georgia, Florida, Alabama, Texas, Arizona, California, Alaska and Ohio)",
     "filter_label": "Filter by state", "unit": "state", "town_label": "Town and state", "town_eg": "Portland, ME",
     "bounds": "[[-124.5, 24.5], [-66.9, 47.5]]", "country": "US"},
    {"key": "uk", "tab": "UK", "href": "/uk.html", "path": "/uk.html", "file": "uk.html", "lang": "en-GB",
     "title": "Women Owned Tattoo Shops in the UK | Women in INK",
     "h1": "Women owned tattoo shops in the UK",
     "lede": "Find a women owned tattoo shop near you in England, Scotland, Wales and Northern Ireland. See their work, catch their flash days and book your next tattoo.",
     "area_long": "the UK (England, Scotland, Wales and Northern Ireland)",
     "filter_label": "Filter by country", "unit": "country", "town_label": "Town or city", "town_eg": "Leeds",
     "bounds": "[[-8.3, 49.9], [1.9, 58.8]]", "country": "UK"},
]
SOURCE_LABEL = {"website": "website", "press": "interview", "directory": "listing page",
                "linktree": "link page", "instagram": "Instagram", "yelp": "Yelp listing", "inink": "InINK page", "google": "Google listing", "facebook": "Facebook page"}
BOOKING_TEXT = {"dm": "Books by DM", "form": "Books by form",
                "phone": "Books by phone", "email": "Books by email",
                "walk ins": "Walk ins welcome", "online": "Books online"}
# consumer friendly tags: key, label, group, hint. Research tags (HQ) map onto these keys.
TAGS = [
    ("fine", "Delicate lines", "look", "Thin, soft linework. Light and subtle."),
    ("bold", "Bold black", "look", "Solid black ink and strong shapes."),
    ("color", "Full color", "look", "Bright, saturated color."),
    ("bng", "Black and grey shading", "look", "Soft shading in black and grey, no color."),
    ("water", "Watercolor look", "look", "Soft color that looks painted on."),
    ("classic", "Classic old school", "style", "Bold outlines, bright colors: roses, swallows, daggers."),
    ("modern", "Modern old school", "style", "Old school with more detail, depth and color."),
    ("photo", "Looks like a photo", "style", "Realistic portraits, animals and objects."),
    ("drawn", "Drawn, like an illustration", "style", "Looks like a drawing or a storybook picture."),
    ("japanese", "Japanese style", "style", "Koi, dragons, waves and flowers in the Japanese tradition."),
    ("patterns", "Patterns and shapes", "style", "Mandalas, dots, lines and geometric designs."),
    ("tiny", "Tiny tattoos", "want", "Small, simple pieces. Great for a first tattoo."),
    ("plants", "Flowers and plants", "want", "Florals, leaves and botanical designs."),
    ("words", "Words and script", "want", "Names, dates, quotes and lettering."),
    ("cover", "Covers old tattoos", "want", "Turns an old tattoo into something new."),
    ("handpoke", "Hand poked, no machine", "want", "Done by hand, dot by dot. Quiet and gentle."),
]
TAG_FROM = {"Fine line": "fine", "Blackwork": "bold", "Color": "color", "Black and grey": "bng",
            "Watercolor": "water", "Traditional": "classic", "Neo traditional": "modern",
            "Realism": "photo", "Illustrative": "drawn", "Japanese": "japanese", "Ornamental": "patterns",
            "Geometric": "patterns", "Micro": "tiny", "Botanical": "plants", "Lettering": "words",
            "Cover ups": "cover", "Handpoke": "handpoke"}
TOP_TAGS = ["fine", "tiny", "plants", "bold", "color", "classic"]
GROUPS = [("look", "The look"), ("style", "The style"), ("want", "What you want")]
SPECIALTIES = ["Fine line", "Blackwork", "Black and grey", "Color", "Traditional", "Neo traditional",
               "Realism", "Illustrative", "Japanese", "Watercolor", "Botanical", "Lettering",
               "Ornamental", "Geometric", "Micro", "Handpoke", "Cover ups"]


def state_path(name, code=""):
    # US states live at /tx/ (with town, style and shop pages under them); UK countries keep /tattoo/<name>.html
    if code and code not in UK_CODES:
        return "/" + code.lower() + "/"
    return "/tattoo/" + slugify(name) + ".html"


def state_file(name, code=""):
    p = state_path(name, code).lstrip("/")
    return p + "index.html" if p.endswith("/") else p


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def fmt_date(iso):
    d = datetime.date.fromisoformat(iso)
    return d.strftime("%b %-d, %Y")


HOW_TO_BOOK = {"walk in": "Walk in on the day", "dm": "DM them to claim a piece",
               "form": "Sign up through their form", "inink": "Book a piece on InINK",
               "link": "Book through their link", "email": "Email them to book",
               "phone": "Call or text to book"}


def fd_label(iso_start, iso_end=""):
    d = datetime.date.fromisoformat(iso_start)
    s = d.strftime("%a %b %-d")
    if iso_end and iso_end != iso_start:
        e = datetime.date.fromisoformat(iso_end)
        s += " to " + (e.strftime("%-d") if e.month == d.month else e.strftime("%b %-d"))
    return s


def prep_flash_days(s, today):
    out = []
    for f in s.get("flash_days", []) or []:
        end = f.get("end_date") or f["date"]
        if end < today.isoformat():
            continue
        g = dict(f)
        g["end"] = end
        g["label"] = fd_label(f["date"], f.get("end_date", ""))
        g["how"] = HOW_TO_BOOK.get((f.get("how_to_book") or "").lower(), f.get("how_to_book", ""))
        if (f.get("how_to_book") or "").lower() == "inink" and not g.get("book_url"):
            g["book_url"] = s.get("inink_url", "")
        out.append(g)
    out.sort(key=lambda g: g["date"])
    return out


def tag_url(u):
    """The plain link (no JavaScript) still says the client came from Women in INK."""
    if not u:
        return ""
    return u + ("&" if "?" in u else "?") + "src=wii"


def booking_text(raw):
    r = (raw or "").lower().strip()
    if not r or r == "unknown":
        return ""
    for k, v in BOOKING_TEXT.items():
        if r.startswith(k):
            return v
    return "Books online" if "online" in r else ""


TODAY = datetime.date.today()


def main():
    # data/shops.json holds every shop's public map fields. The weekly sweep keeps it in step
    # with the HQ prospect records. A shop is on the map when its status is "live".
    shops = []
    for m in json.loads(DATA.read_text()):
        if m.get("status") != "live":
            continue
        s = dict(m)
        s["shop_name"] = m["name"]
        s["flash_days"] = m.get("flash_days", []) or []
        shops.append(s)
    # spread pins that sit on exactly the same spot so they don't cover each other
    by_spot = collections.defaultdict(list)
    for s in shops:
        by_spot[(s["lat"], s["lng"])].append(s)
    for group in by_spot.values():
        if len(group) > 1:
            for i, s in enumerate(group):
                ang = 2 * math.pi * i / len(group)
                s["lat"] += 0.006 * math.sin(ang)
                s["lng"] += 0.008 * math.cos(ang)
    seen = set()
    for s in shops:
        slug = slugify(s["shop_name"] + "-" + s["city"])
        while slug in seen:
            slug += "-2"
        seen.add(slug)
        s["slug"] = slug
        s["source_label"] = SOURCE_LABEL.get(s.get("source_type", "website"), "website")
        s["checked"] = fmt_date(s["checked_on"])
        tl = ["Women owned", booking_text(s.get("booking_method"))]
        if s.get("books_flash") == "yes":
            tl.append("Has flash")
        s["tagline_rest"] = [t for t in tl[1:] if t]
        keys = {TAG_FROM[x] for x in (s.get("specialties") or []) if x in TAG_FROM}
        s["tags"] = [{"key": k, "label": l, "hint": h} for k, l, g, h in TAGS if k in keys]
        s["specialties"] = [t["label"] for t in s["tags"]]
        s["spec_keys"] = " ".join(t["key"] for t in s["tags"])
        s["search_text"] = " ".join([s["shop_name"], s["city"], s["state"], s.get("place_region", "")] + s["specialties"]).lower()
        s.setdefault("instagram_url", "")
        s.setdefault("website", "")
        s.setdefault("inink_url", "")
        # Booking pop-up: only for shops whose "popup" block is switched on in shops.json.
        p = s.get("popup") or {}
        s["popup"] = None
        if p.get("on") and p.get("flash"):
            s["popup"] = {"flash": p["flash"], "request": p.get("request", ""),
                          "flash_open": tag_url(p["flash"]), "request_open": tag_url(p.get("request", ""))}
        s.setdefault("mom_owned", False)
        s.setdefault("mom_note", "")
        s.setdefault("claimed", False)
        s["fd"] = prep_flash_days(s, TODAY)
        s["country"] = "UK" if s["state"] in UK_CODES else "US"
        s["place_region"] = dict(STATES).get(s["state"], s["state"]) if s["country"] == "UK" else s["state"]
    shops.sort(key=lambda s: (s["state"], s["city"], not s["inink_url"], s["shop_name"].lower()))
    all_shops = shops

    def addr(s):
        uk = s["country"] == "UK"
        return {"@type": "PostalAddress", "addressLocality": s["city"],
                "addressRegion": s["place_region"] if uk else s["state"], "addressCountry": "GB" if uk else "US"}

    def rows_for(shops):
        week_end = (TODAY + datetime.timedelta(days=6)).isoformat()
        month_end = (TODAY + datetime.timedelta(days=45)).isoformat()
        week, upcoming = [], []
        for s in shops:
            for f in s["fd"]:
                row = {"shop": s, "f": f}
                if f["date"] <= month_end:
                    upcoming.append(row)
                if f["date"] <= week_end:
                    week.append(row)
        week.sort(key=lambda r: r["f"]["date"])
        upcoming.sort(key=lambda r: r["f"]["date"])
        return week, upcoming

    env = Environment(loader=FileSystemLoader(ROOT / "templates"),
                      autoescape=select_autoescape(["html"]))
    base_css = (ROOT / "templates" / "base.css").read_text()
    OUT.mkdir(exist_ok=True)
    from markupsafe import Markup
    J = lambda o: Markup(json.dumps(o, ensure_ascii=False).replace("</", "<\\/"))
    tabs = [{"key": r["key"], "tab": r["tab"], "href": r["href"]} for r in REGIONS]
    # one page per country (REGIONS) plus one page per state or UK country, so searches like
    # "women owned tattoo shop in Maine" have a page about that place to land on
    # town, shop, style and FAQ pages (pages.py); also gives the state pages their answer line and links
    import pages as search_pages
    import join
    env.globals["join"] = join.JOIN
    extra_paths, state_extra = search_pages.build(env, OUT, all_shops, STATES, Markup(base_css), J, booking_text, TODAY)
    pages = []
    for R in REGIONS:
        country_shops = [s for s in all_shops if s["country"] == R["country"]]
        present = {s["state"] for s in country_shops}
        R = dict(R, area_links=[{"name": n, "href": state_path(n, c)} for c, n in STATES if c in present])
        pages.append((R, country_shops))
        for code, name in STATES:
            st = [s for s in country_shops if s["state"] == code]
            if not st:
                continue
            lats, lngs = [s["lat"] for s in st], [s["lng"] for s in st]
            pad = 0.6 if len(st) == 1 else 0.25
            ex = state_extra.get(code, {})
            pages.append((dict(R, path=state_path(name, code), file=state_file(name, code), answer=ex.get("answer", ""),
                               city_links=ex.get("city_links", []), style_links=ex.get("style_links", []),
                               title=f"Women Owned Tattoo Shops in {name} | Women in INK",
                               h1=f"Women owned tattoo shops in {name}",
                               lede=f"Find a women owned tattoo shop near you in {name}. See their work, catch their flash days and book your next tattoo.",
                               area_long=name, area_links=[], state_page=True,
                               bounds=json.dumps([[round(min(lngs) - pad, 3), round(min(lats) - pad, 3)],
                                                  [round(max(lngs) + pad, 3), round(max(lats) + pad, 3)]])), st))
    for R, shops in pages:
        present = {s["state"] for s in shops}
        states = [{"code": c, "name": n} for c, n in STATES if c in present]
        items = []
        for i, s in enumerate(shops, 1):
            biz = {"@type": "TattooParlor", "name": s["shop_name"], "address": addr(s)}
            if s["website"]:
                biz["url"] = s["website"]
            if s["instagram_url"]:
                biz["sameAs"] = [s["instagram_url"]]
            items.append({"@type": "ListItem", "position": i, "item": biz})
        jsonld = {"@context": "https://schema.org", "@type": "ItemList",
                  "name": "Women owned tattoo shops in " + R["area_long"], "itemListElement": items}
        week, _ = rows_for(shops)
        public = [dict({k: s[k] for k in ("slug", "shop_name", "city", "state", "lat", "lng")},
                       region=s["place_region"], fd=[[f["date"], f["end"]] for f in s["fd"]]) for s in shops]
        (OUT / R["file"]).parent.mkdir(parents=True, exist_ok=True)
        (OUT / R["file"]).write_text(env.get_template("index.html").render(
            R=R, regions=tabs, shops=shops, states=states, count=len(shops), base_css=Markup(base_css),
            any_flash=any(s.get("books_flash") == "yes" for s in shops),
            any_mom=any(s["mom_owned"] for s in shops),
            any_inink=any(s["inink_url"] for s in shops),
            week=week, any_fd=any(s["fd"] for s in shops),
            tag_groups=[{"name": gn, "tags": [{"key": k, "label": l, "hint": h, "top": k in TOP_TAGS}
                          for k, l, g2, h in TAGS if g2 == g and any(k in s["spec_keys"].split() for s in shops)]}
                         for g, gn in GROUPS],
            top_tags=[{"key": k, "label": l, "hint": h} for k, l, g, h in TAGS if k in TOP_TAGS and any(k in s["spec_keys"].split() for s in shops)],
            jsonld=J(jsonld), shops_json=J(public)))
        print(R["file"], len(shops))

    week, upcoming = rows_for(all_shops)
    events = []
    for r in upcoming:
        s, f = r["shop"], r["f"]
        ev = {"@type": "Event", "name": f"{f.get('title') or 'Flash day'} at {s['shop_name']}",
              "startDate": f["date"], "endDate": f["end"],
              "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
              "location": {"@type": "Place", "name": s["shop_name"], "address": addr(s)},
              "organizer": {"@type": "Organization", "name": s["shop_name"],
                            "url": s["website"] or s["instagram_url"]}}
        if f.get("offer"):
            ev["description"] = f["offer"]
        if f.get("post_url"):
            ev["url"] = f["post_url"]
        events.append(ev)
    (OUT / "inink.html").write_text(env.get_template("inink.html").render(base_css=Markup(base_css)))
    (OUT / "about.html").write_text(env.get_template("about.html").render(
        base_css=Markup(base_css), updated=fmt_date(datetime.date.today().isoformat())))
    (OUT / "flash-days.html").write_text(env.get_template("flash-days.html").render(
        base_css=Markup(base_css), upcoming=upcoming, week_count=len(week),
        updated=fmt_date(TODAY.isoformat()),
        jsonld=J({"@context": "https://schema.org", "@graph": events})))
    (OUT / "join").mkdir(exist_ok=True)
    (OUT / "join" / "index.html").write_text(join.render(env, Markup(base_css), J, search_pages.SHARE_TAGS, SPECIALTIES))
    if join.LIST_LIVE:
        import artists
        (OUT / "artists").mkdir(exist_ok=True)
        (OUT / "artists" / "index.html").write_text(artists.render(env, Markup(base_css), J, search_pages.SHARE_TAGS, SPECIALTIES))
    # old US state addresses move to /tx/ style addresses
    moved = "".join(f"/tattoo/{slugify(n)}.html {state_path(n, c)} 301\n" for c, n in STATES if c not in UK_CODES)
    (OUT / "_redirects").write_text(
        "https://womeninink.uk/* https://womeninink.com/uk.html 301!\n"
        "https://www.womeninink.uk/* https://womeninink.com/uk.html 301!\n" + moved)
    bots = ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot",
            "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot"]
    (OUT / "robots.txt").write_text("".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
                                    + "User-agent: *\nAllow: /\n\nSitemap: https://womeninink.com/sitemap.xml\n")
    paths = [R["path"] for R, _ in pages] + ["/flash-days.html", "/about.html", "/inink.html", "/join/"] + (["/artists/"] if join.LIST_LIVE else []) + extra_paths
    today = datetime.date.today().isoformat()
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>https://womeninink.com{p}</loc><lastmod>{today}</lastmod></url>\n" for p in paths)
        + "</urlset>\n")
    print("sitemap", len(paths), "pages")
    shops = all_shops
    print(f"built {len(shops)} listings into {OUT}")


if __name__ == "__main__":
    main()
