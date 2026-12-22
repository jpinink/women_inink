"""Add approved artist signups to data/artists.json.

1. Download the "artist" form as CSV from Netlify (keep it out of this repo: it has emails).
2. python3 tools/import_artists.py signups.csv                     lists who is waiting
3. python3 tools/import_artists.py signups.csv --approve handle1 handle2
4. python3 build.py, commit and push.

Photos: open each photo link this prints, save it as <handle>.jpg in a folder outside this repo and
add --photos <folder>. A photo is only used when the artist ticked that it's their own work and the
client is OK with it. It gets shrunk and its hidden details (location, phone) are removed.

This repo is public. Emails never get written, and only what an artist chose to show is.
"""
import argparse, csv, json, pathlib, re, sys
from PIL import Image, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import artists  # noqa: E402

# the CSV may use the form's field names or the labels people see
ALIASES = {"your_name_or_artist_name": "name", "town_or_city": "town", "state_or_region_optional": "region",
           "shop_or_studio_optional": "shop_name", "languages_you_speak_optional": "languages",
           "pronouns_optional": "pronouns", "one_photo_of_a_tattoo_you_did_optional": "photo"}


def key(h):
    k = re.sub(r"[^a-z0-9]+", "_", (h or "").lower()).strip("_")
    return ALIASES.get(k, k)


def handle(raw):
    h = re.sub(r"^(https?://)?(www\.)?instagram\.com/", "", raw.strip(), flags=re.I)
    h = re.split(r"[/?#]", h.lstrip("@"))[0].lower()
    return h if re.fullmatch(r"[a-z0-9._]{1,30}", h) else ""


def public(row):
    """Only what the artist chose to show."""
    yes = lambda k: row.get(k, "").strip().lower() == "yes"
    out = {"name": row["name"].strip(), "instagram": handle(row["instagram"]), "town": row["town"].strip(),
           "region": row.get("region", "").strip(), "country": row["country"].strip(), "shop": row.get("shop_name", "").strip(),
           "styles": [s.strip() for s in row.get("styles", "").split(",") if s.strip()],
           "shows": [k for k in artists.ABOUT if yes("show_" + k)] + [k for k in artists.WORK if yes(k)],
           "languages": row.get("languages", "").strip(), "pronouns": row.get("pronouns", "").strip()}
    return {k: v for k, v in out.items() if v}


def save_photo(src, h):
    """A clean copy at site/artists/photos/: right way up, 1000px at most, no hidden details."""
    out = ROOT / "site" / "artists" / "photos" / f"{h}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((1000, 1000))
    clean = Image.new("RGB", im.size)
    clean.paste(im)
    clean.save(out, quality=84)
    return f"/artists/photos/{h}.jpg"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--approve", nargs="*", default=[])
    ap.add_argument("--photos", type=pathlib.Path)
    a = ap.parse_args()
    current = {p["instagram"]: p for p in json.loads(artists.DATA.read_text())}
    signups = {}
    with open(a.csv, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            row = {key(k): v or "" for k, v in r.items()}
            if "listed" not in row or "country" not in row:
                sys.exit("This CSV is missing the listed or country column. Is it the artist form?")
            if row["listed"].strip().lower() != "yes" or row.get("email", "").strip().lower().endswith("@example.com"):
                continue
            if not (row["name"].strip() and row["town"].strip() and row["country"].strip() and handle(row["instagram"])):
                print("SKIPPED, needs a look:", row.get("name"), row.get("instagram"))
                continue
            when = row.get("created_at", "")
            h = handle(row["instagram"])
            if h not in signups or when >= signups[h][0]:  # newest signup wins
                link = row.get("photo", "").strip() if row.get("photo_ok", "").strip().lower() == "yes" else ""
                signups[h] = (when, public(row), link)
    want = {handle(x) for x in a.approve}
    for h in sorted(want - set(signups)):
        print("NOT FOUND in the CSV:", h)
    for h in sorted(want & set(signups)):
        keep = {k: v for k, v in current.get(h, {}).items() if k in ("inink_url", "photo")}
        print("updated" if h in current else "added", h)
        current[h] = {**signups[h][1], **keep}
        link = signups[h][2]
        if link:
            src = next((f for f in sorted(a.photos.glob(h + ".*")) if f.stem.lower() == h), None) if a.photos else None
            if src:
                current[h]["photo"] = save_photo(src, h)
            else:
                print("  photo to save as", h + ".jpg:", link)
    if want:
        artists.DATA.write_text(json.dumps([current[h] for h in sorted(current)], indent=1, ensure_ascii=False) + "\n")
    for h, (_, p, link) in sorted(signups.items()):
        if h not in current:
            print("waiting:", h, "|", p["name"], "|", p["town"] + ", " + p["country"], "| photo: " + link if link else "| no photo")


if __name__ == "__main__":
    main()
