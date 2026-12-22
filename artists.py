"""The public artist list at /artists/ (templates/artists.html), from data/artists.json.

The page is only written once join.LIST_LIVE is True. data/artists.json is in a public repo, so it
holds only what an artist chose to show: tools/import_artists.py is the one way in.
"""
import json, pathlib
from collections import Counter
import join

DATA = pathlib.Path(__file__).parent / "data" / "artists.json"
# field: (words on the card, words on the filter button)
ABOUT = {"woman": ("Woman", "Women"), "lgbtq": ("LGBTQ+", "LGBTQ+"), "artist_of_color": ("Artist of color", "Artists of color"),
         "mom": ("Mom", "Moms"), "shop_owner": ("Shop owner", "Shop owners"), "apprentice": ("Apprentice", "Apprentices"),
         "travels": ("Does guest spots", "Does guest spots")}
WORK = {"dark_skin": ("Experienced with dark skin tones", "Dark skin tones"),
        "scar_mastectomy": ("Scar or mastectomy tattoos", "Scar or mastectomy"),
        "quiet_space": ("Private or quiet space", "Private or quiet space")}
FILTER_ORDER = ["woman", "lgbtq", "artist_of_color", "dark_skin", "scar_mastectomy", "quiet_space"]


def prep(raw):
    people = []
    for a in raw:
        p = dict(a)
        shown = a.get("shows", [])
        p["has"] = shown
        p["tags"] = [ABOUT[k][0] for k in ABOUT if k in shown]
        p["notes"] = [WORK[k][0] for k in WORK if k in shown]
        if a.get("languages"):
            p["notes"].append("Speaks " + a["languages"])
        p["styles"] = a.get("styles", [])
        p["place"] = ", ".join(x for x in (a["town"], a.get("region")) if x)
        p["search"] = " ".join(x for x in (a["name"], a["instagram"], a["town"], a.get("region"), a.get("shop"), a["country"]) if x)
        people.append(p)
    # same rule as the shops: by place, and in each town artists on InINK come first
    rank = {c: i for i, c in enumerate(join.TOP_COUNTRIES)}
    people.sort(key=lambda p: (rank.get(p["country"], 99), p["country"], (p.get("region") or "").lower(), p["town"].lower(),
                               not p.get("inink_url"), p["name"].lower()))
    return people


def render(env, base_css, J, share_tags, styles, raw=None):
    people = prep(json.loads(DATA.read_text()) if raw is None else raw)
    countries = Counter(p["country"] for p in people)  # keeps the page order
    by_style = Counter(s for p in people for s in p["styles"])
    have = Counter(k for p in people for k in p["has"])
    names = {**ABOUT, **WORK}
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": join.JOIN["list_h1"], "itemListElement": [
        {"@type": "ListItem", "position": i, "item": {"@type": "Person", "name": p["name"], "jobTitle": "Tattoo artist",
         "sameAs": [f"https://www.instagram.com/{p['instagram']}/"]}} for i, p in enumerate(people, 1)]}
    return env.get_template("artists.html").render(
        base_css=base_css, title=join.JOIN["list_title"], desc=join.JOIN["list_lede"], path="/artists/", crumbs=[],
        share_tags=share_tags, jsonld=J(ld), people=people, countries=countries,
        areas=[(c, [p for p in people if p["country"] == c]) for c in countries],
        styles=[(s, by_style[s]) for s in styles if by_style[s]],
        filters=[{"name": k, "chip": names[k][1], "count": have[k]} for k in FILTER_ORDER if k in have])
