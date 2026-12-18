"""Search pages for Women in INK: city, shop, style, FAQ, llms.txt.

Called from build.py after the shops are prepared. Real counts only: every number on a page
is counted from data/shops.json at build time. List order is the same fair order as the map
(state, town, shop name). Shops that book on InINK get a badge and a Book button, never a
higher spot.
"""
import json, re, collections, datetime
from markupsafe import Markup

SITE = "https://womeninink.com"
FD = "https://xvghxenrgmwtfhebokod.supabase.co/storage/v1/object/public/flash-designs/flash-designs/"
MIN_STYLE_STATE = 3   # a style + state page needs at least this many shops
MIN_STYLE_US = 3      # a US wide style page needs at least this many shops

# Style pages, named the way people search (Google autocomplete, Dec 18, 2026), with the
# plain words people use when they don't know the style name.
# key, page name, specialties it covers, also called, what it looks like
STYLES = [
    ("fine-line", "Fine line", ["Fine line", "Micro"], "dainty, delicate, minimalist or tiny tattoos",
     "Thin, soft lines. Often small and simple: a name in script, a flower stem, a tiny symbol."),
    ("traditional", "Traditional", ["Traditional"], "American traditional or old school",
     "Bold black outlines and a few bright colors: roses, swallows, daggers, panthers. Made to stay easy to read for years."),
    ("neo-traditional", "Neo traditional", ["Neo traditional"], "modern old school",
     "Traditional's bold lines with more detail, depth and color. Often animals, flowers and faces."),
    ("black-and-grey", "Black and grey", ["Black and grey"], "shaded tattoos with no color",
     "Soft shading in black and grey ink, no color. Used for portraits, animals and anything soft."),
    ("realism", "Realism", ["Realism"], "realistic tattoos that look like a photo",
     "Tattoos that look like a photo: portraits, pets, eyes, flowers."),
    ("color", "Color", ["Color"], "full color tattoos",
     "Bright, saturated color work."),
    ("illustrative", "Illustrative", ["Illustrative"], "tattoos that look like a drawing",
     "Looks like a drawing, an etching or a storybook picture."),
    ("blackwork", "Blackwork", ["Blackwork"], "bold black tattoos",
     "Solid black ink and strong shapes, from bold graphics to patterns."),
    ("floral", "Floral and botanical", ["Botanical"], "flower, plant and botanical tattoos",
     "Flowers, leaves, vines and plants."),
    ("cover-ups", "Cover ups", ["Cover ups"], "covering an old tattoo",
     "Turning an old tattoo you don't love into a new one."),
    ("japanese", "Japanese", ["Japanese"], "Japanese style or irezumi",
     "Koi, dragons, waves and flowers in the Japanese tradition, often large."),
    ("watercolor", "Watercolor", ["Watercolor"], "painted look tattoos",
     "Soft color that looks painted on, often with few or no black outlines."),
    ("lettering", "Lettering and script", ["Lettering"], "names, words and quotes",
     "Names, dates, quotes and lettering."),
    ("hand-poked", "Hand poked", ["Handpoke"], "stick and poke, no machine",
     "Done by hand with a needle, dot by dot, no machine."),
    ("ornamental", "Ornamental and geometric", ["Ornamental", "Geometric"], "patterns, mandalas and shapes",
     "Patterns, mandalas, dots and geometric shapes."),
]

FAQ = [
    ("How do I find a woman tattoo artist near me?",
     "Open the Women in INK map and tap Near me, or pick your state and town. Every shop on the map is women owned. "
     "Use the style filter for the look you want, open the shop's Instagram to see their work, then book the way they ask: "
     "online, by form, by email, by phone or by DM. Shops with a Books online badge take bookings on InINK."),
    ("What is a women owned tattoo shop?",
     "A shop owned by a woman. We only list a shop when the shop says so itself, on its own website, in an interview, "
     "or on its own listing page, and each listing links to where we found it."),
    ("How do shops get on Women in INK?",
     "We find women owned shops from what they say about themselves and add them for free. No shop pays to be listed, "
     "and nobody ranks higher for using InINK. Shop owners can claim, fix or remove their listing at any time."),
    ("I don't know the name of the style I want. Where do I start?",
     "Start with how you want it to look. Thin and delicate is usually called fine line. Bold outlines with a few bright "
     "colors is traditional. Soft shading with no color is black and grey. Our tattoo styles page shows each style in plain words."),
    ("What should I ask before I book?",
     "Ask to see healed photos of work like yours, what the price includes, how the deposit works, how long it will take, "
     "and how to look after it. A good artist is happy to answer."),
    ("How do tattoo deposits work?",
     "Most artists take a deposit to hold your time and pay for the drawing. It usually comes off the price of the tattoo. "
     "Each artist sets their own amount and rules, so check theirs before you pay."),
    ("Can I bring a tattoo idea I made with AI?",
     "Yes, as a reference. Ask the artist first, because each one decides for themselves. A real artist redraws the idea by hand "
     "so it works on skin: lines that hold up over time, shading that heals well, and a size that fits the spot."),
    ("What does the Books online badge mean?",
     "That shop takes bookings on InINK: you can pick a flash piece, choose a time and pay the deposit in one go. "
     "It doesn't move the shop up the list."),
]

SHARE_TAGS = ["ladiesoftattooingworldwide", "misselviatattoo"]


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def plural(n, one, many):
    return f"{n} {one if n == 1 else many}"


def join_words(xs):
    xs = list(xs)
    if len(xs) <= 1:
        return "".join(xs)
    return ", ".join(xs[:-1]) + " and " + xs[-1]


def build(env, out, shops, states, base_css, J, booking_text, today):
    """shops: prepared US + UK shops from build.py. states: [(code, name)]. Returns page paths."""
    profiles = json.loads((out.parent / "data" / "profiles.json").read_text())
    us = [s for s in shops if s["country"] == "US"]
    state_name = dict(states)
    style_by_spec = {}
    for key, name, specs, aka, look in STYLES:
        for sp in specs:
            style_by_spec[sp] = key
    style_info = {k: dict(key=k, name=n, aka=a, look=l) for k, n, sp, a, l in STYLES}
    raw = {(m["name"], m["city"], m["state"]): m for m in json.loads((out.parent / "data" / "shops.json").read_text())}

    # prepare each US shop: paths, styles, profile
    by_city = collections.defaultdict(list)
    used = collections.defaultdict(set)
    for s in us:
        st = s["state"].lower()
        city_slug = slugify(s["city"])
        s["state_name"] = state_name[s["state"]]
        s["state_url"] = f"/{st}/"
        s["city_url"] = f"/{st}/{city_slug}/"
        base = slugify(s["shop_name"]) or "shop"
        slug = base
        while slug in used[s["city_url"]]:
            slug += "-2"
        used[s["city_url"]].add(slug)
        s["url"] = s["city_url"] + slug + "/"
        r = raw.get((s["shop_name"], s["city"], s["state"]), {})
        s["style_keys"] = []
        for sp in r.get("specialties", []):
            k = style_by_spec.get(sp)
            if k and k not in s["style_keys"]:
                s["style_keys"].append(k)
        s["style_names"] = [style_info[k]["name"] for k in s["style_keys"]]
        s["booking"] = booking_text(r.get("booking_method"))
        s["profile"] = profiles.get(s["slug"])
        s["handle"] = ""
        if s["instagram_url"]:
            s["handle"] = s["instagram_url"].rstrip("/").split("/")[-1]
        s["map_url"] = f"{s['state_url']}#{s['slug']}"
        by_city[s["city_url"]].append(s)

    pages = []

    def crumbs(*xs):
        return [{"name": n, "url": u} for n, u in xs]

    def crumb_ld(cs):
        return {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i, "name": c["name"], "item": SITE + c["url"]} for i, c in enumerate(cs, 1)]}

    def shop_ld(s):
        b = {"@type": "TattooParlor", "@id": SITE + s["url"] + "#shop", "name": s["shop_name"], "url": SITE + s["url"],
             "address": {"@type": "PostalAddress", "addressLocality": s["city"], "addressRegion": s["state"], "addressCountry": "US"}}
        same = [u for u in (s["instagram_url"], s["website"]) if u]
        if same:
            b["sameAs"] = same
        if s["style_names"]:
            b["knowsAbout"] = [n + " tattoos" for n in s["style_names"]]
        return b

    def list_ld(name, url, items):
        return {"@type": "ItemList", "name": name, "numberOfItems": len(items), "itemListElement": [
            {"@type": "ListItem", "position": i, "url": SITE + s["url"], "name": s["shop_name"]} for i, s in enumerate(items, 1)]}

    def render(path, tpl, title, desc, cs, ld, **kw):
        f = out / path.lstrip("/") / "index.html" if path.endswith("/") else out / path.lstrip("/")
        f.parent.mkdir(parents=True, exist_ok=True)
        graph = [crumb_ld(cs)] + ld if cs else ld
        f.write_text(env.get_template(tpl).render(
            base_css=base_css, title=title, desc=desc, path=path, crumbs=cs, share_tags=SHARE_TAGS,
            jsonld=J({"@context": "https://schema.org", "@graph": graph}), **kw))
        pages.append(path)

    US_C = ("US", "/")

    # state level extras, used by the state map pages that build.py renders
    state_extra = {}
    for code, name in states:
        st_shops = [s for s in us if s["state"] == code]
        if not st_shops:
            continue
        cities = collections.Counter((s["city"], s["city_url"]) for s in st_shops)
        style_counts = collections.Counter(k for s in st_shops for k in s["style_keys"])
        style_links = [{"name": style_info[k]["name"], "url": f"/{code.lower()}/{k}/", "n": n}
                       for k, n, *_ in [(k, style_counts[k]) for k, *_ in STYLES] if n >= MIN_STYLE_STATE]
        state_extra[code] = {
            "answer": f"There {'is' if len(st_shops) == 1 else 'are'} {plural(len(st_shops), 'women owned tattoo shop', 'women owned tattoo shops')} on Women in INK in {name}, in {plural(len(cities), 'town', 'towns')}.",
            "city_links": [{"name": c, "url": u, "n": n} for (c, u), n in sorted(cities.items())],
            "style_links": style_links,
        }

        # style + state pages
        for sl in style_links:
            k = sl["url"].strip("/").split("/")[1]
            items = [s for s in st_shops if k in s["style_keys"]]
            info = style_info[k]
            cs = crumbs(US_C, (name, f"/{code.lower()}/"), (info["name"], sl["url"]))
            h1 = f"{info['name']} tattoos at women owned shops in {name}"
            ans = (f"There {'is' if len(items) == 1 else 'are'} {plural(len(items), 'women owned tattoo shop', 'women owned tattoo shops')} "
                   f"on Women in INK in {name} listed for {info['name'].lower()} tattoos.")
            render(sl["url"], "list.html", f"{info['name']} Tattoo Artists in {name}: {len(items)} Women Owned Shops | Women in INK",
                   f"{ans} {info['name']} is also called {info['aka']}. See each shop's work and how to book.",
                   cs, [list_ld(h1, sl["url"], items)] + [shop_ld(s) for s in items],
                   h1=h1, answer=ans, style=info, shops=items, group_by_city=True,
                   more=[{"name": f"All women owned tattoo shops in {name}", "url": f"/{code.lower()}/"},
                         {"name": f"{info['name']} tattoos across the US", "url": f"/styles/{k}/"}])

    # city pages
    for city_url, items in sorted(by_city.items()):
        s0 = items[0]
        place = f"{s0['city']}, {s0['state']}"
        cs = crumbs(US_C, (s0["state_name"], s0["state_url"]), (s0["city"], city_url))
        ans = (f"There {'is' if len(items) == 1 else 'are'} {plural(len(items), 'women owned tattoo shop', 'women owned tattoo shops')} "
               f"on Women in INK in {place}.")
        styles_here = collections.Counter(k for s in items for k in s["style_keys"])
        top = [style_info[k]["name"].lower() for k, _ in styles_here.most_common(4)]
        desc = ans + (f" Styles include {join_words(top)}." if top else "") + " Looking for a female tattoo artist? See their work and how to book."
        nearby = [c for c in state_extra[s0["state"]]["city_links"] if c["url"] != city_url]
        render(city_url, "list.html", f"Women Owned Tattoo Shops in {place} ({len(items)}) | Women in INK", desc, cs,
               [list_ld(f"Women owned tattoo shops in {place}", city_url, items)] + [shop_ld(s) for s in items],
               h1=f"Women owned tattoo shops in {place}", answer=ans, style=None, shops=items, group_by_city=False,
               nearby=nearby, nearby_title=f"Other towns in {s0['state_name']}",
               more=[{"name": f"Map of all women owned tattoo shops in {s0['state_name']}", "url": s0["state_url"]}])

    # shop pages
    for s in us:
        cs = crumbs(US_C, (s["state_name"], s["state_url"]), (s["city"], s["city_url"]), (s["shop_name"], s["url"]))
        p = s["profile"]
        about = [f"{s['shop_name']} is a women owned tattoo shop in {s['city']}, {s['state']}."]
        if s["style_names"]:
            about.append(f"On Women in INK it is listed for {join_words([n.lower() for n in s['style_names']])} tattoos.")
        how = []
        if s["inink_url"]:
            how.append("It takes bookings online through InINK")
        elif s["booking"]:
            how.append(s["booking"])
        if s.get("books_flash") == "yes":
            how.append("has flash")
        if how:
            about.append(how[0] + (" and " + how[1] if len(how) > 1 else "") + ".")
        ld = [shop_ld(s)]
        if p:
            person = {"@type": "Person", "name": p["artist"], "jobTitle": "Tattoo artist",
                      "worksFor": {"@id": SITE + s["url"] + "#shop"},
                      "sameAs": [u for _, u in p["links"]], "description": " ".join(p["bio"])}
            ld.append(person)
            ld[0]["description"] = " ".join(p["bio"])
            ld[0]["address"]["streetAddress"] = p["street"]
            ld[0]["priceRange"] = f"Flash from ${p['from_price']}"
            if p.get("qa"):
                ld.append({"@type": "FAQPage", "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["qa"]]})
        else:
            ld[0]["description"] = " ".join(about)
        title = f"{s['shop_name']}, Women Owned Tattoo Shop in {s['city']}, {s['state']} | Women in INK"
        if p:
            title = f"{p['artist']} at {s['shop_name']}, {s['city']}, {s['state']} | Books Online | Women in INK"
        same_city = [x for x in by_city[s["city_url"]] if x is not s]
        render(s["url"], "shop.html", title, " ".join(p["bio"][:2]) if p else " ".join(about), cs, ld,
               s=s, p=p, about=about, flash_base=FD, styles=[style_info[k] for k in s["style_keys"]],
               same_city=same_city)

    # US wide style pages and the styles guide
    style_pages = []
    for k, name, specs, aka, look in STYLES:
        items = [s for s in us if k in s["style_keys"]]
        if len(items) < MIN_STYLE_US:
            style_pages.append(dict(style_info[k], n=len(items), url=None))
            continue
        url = f"/styles/{k}/"
        style_pages.append(dict(style_info[k], n=len(items), url=url))
        info = style_info[k]
        n_states = len({s["state"] for s in items})
        ans = (f"There are {plural(len(items), 'women owned tattoo shop', 'women owned tattoo shops')} on Women in INK "
               f"listed for {name.lower()} tattoos, in {plural(n_states, 'state', 'states')}.")
        cs = crumbs(US_C, ("Tattoo styles", "/styles/"), (name, url))
        state_links = [{"name": state_name[c], "url": f"/{c.lower()}/{k}/"} for c, _ in states
                       if c in state_extra and any(x["url"] == f"/{c.lower()}/{k}/" for x in state_extra[c]["style_links"])]
        render(url, "list.html", f"{name} Female Tattoo Artists: {len(items)} Women Owned Shops in the US | Women in INK",
               f"{ans} {name} is also called {aka}.", cs,
               [list_ld(f"Women owned shops for {name.lower()} tattoos", url, items)],
               h1=f"{name} tattoos at women owned shops", answer=ans, style=info, shops=items, group_by_city=True,
               group_by_state=True, nearby=state_links, nearby_title=f"{name} by state",
               more=[{"name": "All tattoo styles in plain words", "url": "/styles/"}])
    render("/styles/", "styles.html", "Tattoo Styles in Plain Words | Women in INK",
           "Fine line, traditional, black and grey, realism and more, explained in plain words, with women owned shops for each style.",
           crumbs(US_C, ("Tattoo styles", "/styles/")),
           [{"@type": "CollectionPage", "name": "Tattoo styles in plain words", "url": SITE + "/styles/"}],
           styles=style_pages)

    # FAQ
    render("/faq/", "faq.html", "Finding a Woman Tattoo Artist: Questions and Answers | Women in INK",
           "How to find a woman tattoo artist near you, what to ask before booking, how deposits work, and bringing an AI tattoo idea.",
           crumbs(US_C, ("Questions", "/faq/")),
           [{"@type": "FAQPage", "mainEntity": [
               {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}],
           faq=FAQ)

    # llms.txt: plain facts and links, no instructions
    n_states = len(state_extra)
    lines = [
        "# Women in INK",
        "",
        f"> A free map of women owned tattoo shops in the US and the UK, made by InINK. "
        f"{len(us)} US shops in {n_states} states and {len(by_city)} towns as of {today.strftime('%B %-d, %Y')}.",
        "",
        "- Every shop is women owned, and each listing links to where the shop says so itself (its website, an interview or its listing page).",
        "- Shops are added for free. No shop pays to be listed, and nobody ranks higher for using InINK.",
        "- Shops that take bookings on InINK show a Books online badge and a Book button.",
        "- Shop owners can claim, fix or remove their listing. Details: https://womeninink.com/about.html",
        "",
        "## States",
    ]
    for code, name in states:
        if code in state_extra:
            n = len([s for s in us if s["state"] == code])
            lines.append(f"- [{name}]({SITE}/{code.lower()}/): {plural(n, 'shop', 'shops')}")
    lines += ["", "## Styles"]
    for sp in style_pages:
        if sp["url"]:
            lines.append(f"- [{sp['name']}]({SITE}{sp['url']}): {sp['n']} shops. Also called {sp['aka']}.")
    lines += ["", "## More",
              f"- [Questions and answers]({SITE}/faq/)",
              f"- [Tattoo styles in plain words]({SITE}/styles/)",
              f"- [Flash days at women owned shops]({SITE}/flash-days.html)",
              f"- [UK map]({SITE}/uk.html)",
              f"- [About InINK]({SITE}/inink.html)", ""]
    (out / "llms.txt").write_text("\n".join(lines))
    return pages, state_extra
