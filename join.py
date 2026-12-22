"""Words and choices for the artist sign up page at /join/ (templates/join.html).

INCLUDE_LGBTQ: True = one list for women and LGBTQ+ artists. False = women only (if LGBTQ+
artists get their own site). It changes the wording here, on the map pages and on about.html.
Signups land in the Netlify form called "artist", the same one the old pop-up used.
"""
INCLUDE_LGBTQ = True
# True = the public list at /artists/ is built and linked, and the "not live yet" lines go away
LIST_LIVE = False

WHO = "women and LGBTQ+ tattoo artists" if INCLUDE_LGBTQ else "women who tattoo"

ABOUT = [{"name": "woman", "label": "I'm a woman"}]
if INCLUDE_LGBTQ:
    ABOUT.append({"name": "lgbtq", "label": "I'm LGBTQ+"})
ABOUT += [
    {"name": "mom", "label": "I'm a mom in tattooing"},
    {"name": "artist_of_color", "label": "I'm an artist of color"},
    {"name": "shop_owner", "label": "I own my shop or studio"},
    {"name": "apprentice", "label": "I'm an apprentice"},
    {"name": "travels", "label": "I travel or do guest spots"},
]
# about their work, not who they are: these show on the listing, and the form says so
WORK = [
    {"name": "dark_skin", "label": "Experienced with dark skin tones"},
    {"name": "scar_mastectomy", "label": "Scar or mastectomy tattoos"},
    {"name": "quiet_space", "label": "Private or quiet space"},
]

JOIN = {
    "who": WHO,
    "lgbtq": INCLUDE_LGBTQ,
    "title": ("Women and LGBTQ+ Tattoo Artists: Sign Up" if INCLUDE_LGBTQ else "Women Tattoo Artists: Sign Up") + " | Women in INK",
    "h1": "Women and LGBTQ+ tattoo artists, join the list" if INCLUDE_LGBTQ else "Women who tattoo, join the list",
    "lede": f"We're building a list of {WHO} everywhere, at any shop, so people can find you and your work.",
    "desc": f"A free list of {WHO} everywhere, at any shop. Add your name, town, styles and Instagram.",
    "agree": ("I'm a woman, LGBTQ+ or both, I tattoo, and I'd like to be listed." if INCLUDE_LGBTQ
              else "I'm a woman who tattoos and I'd like to be listed."),
    "list_live": LIST_LIVE,
    "list_h1": "Women and LGBTQ+ tattoo artists" if INCLUDE_LGBTQ else "Women who tattoo",
    "list_title": ("Women and LGBTQ+ Tattoo Artists" if INCLUDE_LGBTQ else "Female Tattoo Artists") + " Near You | Women in INK",
    "list_lede": f"Find {WHO} by town, country and style. Every artist here signed up themselves.",
    "about": ABOUT,
    "work": WORK,
}

TOP_COUNTRIES = ["United States", "United Kingdom", "Canada", "Australia", "Ireland"]
COUNTRIES = """Afghanistan|Albania|Algeria|Andorra|Angola|Antigua and Barbuda|Argentina|Armenia|Aruba|Austria|Azerbaijan|Bahamas|Bahrain|Bangladesh|Barbados|Belarus|Belgium|Belize|Benin|Bermuda|Bhutan|Bolivia|Bosnia and Herzegovina|Botswana|Brazil|Brunei|Bulgaria|Burkina Faso|Burundi|Cambodia|Cameroon|Cape Verde|Cayman Islands|Central African Republic|Chad|Chile|China|Colombia|Comoros|Congo|Costa Rica|Croatia|Cuba|Curaçao|Cyprus|Czechia|Democratic Republic of the Congo|Denmark|Djibouti|Dominica|Dominican Republic|Ecuador|Egypt|El Salvador|Equatorial Guinea|Eritrea|Estonia|Eswatini|Ethiopia|Fiji|Finland|France|French Polynesia|Gabon|Gambia|Georgia|Germany|Ghana|Gibraltar|Greece|Greenland|Grenada|Guam|Guatemala|Guernsey|Guinea|Guinea-Bissau|Guyana|Haiti|Honduras|Hong Kong|Hungary|Iceland|India|Indonesia|Iran|Iraq|Isle of Man|Israel|Italy|Ivory Coast|Jamaica|Japan|Jersey|Jordan|Kazakhstan|Kenya|Kiribati|Kosovo|Kuwait|Kyrgyzstan|Laos|Latvia|Lebanon|Lesotho|Liberia|Libya|Liechtenstein|Lithuania|Luxembourg|Macau|Madagascar|Malawi|Malaysia|Maldives|Mali|Malta|Marshall Islands|Mauritania|Mauritius|Mexico|Micronesia|Moldova|Monaco|Mongolia|Montenegro|Morocco|Mozambique|Myanmar|Namibia|Nauru|Nepal|Netherlands|New Caledonia|New Zealand|Nicaragua|Niger|Nigeria|North Korea|North Macedonia|Norway|Oman|Pakistan|Palau|Palestine|Panama|Papua New Guinea|Paraguay|Peru|Philippines|Poland|Portugal|Puerto Rico|Qatar|Romania|Russia|Rwanda|Saint Kitts and Nevis|Saint Lucia|Saint Vincent and the Grenadines|Samoa|San Marino|Sao Tome and Principe|Saudi Arabia|Senegal|Serbia|Seychelles|Sierra Leone|Singapore|Slovakia|Slovenia|Solomon Islands|Somalia|South Africa|South Korea|South Sudan|Spain|Sri Lanka|Sudan|Suriname|Sweden|Switzerland|Syria|Taiwan|Tajikistan|Tanzania|Thailand|Timor-Leste|Togo|Tonga|Trinidad and Tobago|Tunisia|Turkey|Turkmenistan|Tuvalu|US Virgin Islands|Uganda|Ukraine|United Arab Emirates|Uruguay|Uzbekistan|Vanuatu|Vatican City|Venezuela|Vietnam|Yemen|Zambia|Zimbabwe|Somewhere else""".split("|")


def render(env, base_css, J, share_tags, styles):
    """The finished /join/ page."""
    return env.get_template("join.html").render(
        base_css=base_css, title=JOIN["title"], desc=JOIN["desc"], path="/join/", crumbs=[], share_tags=share_tags,
        jsonld=J({"@context": "https://schema.org", "@type": "WebPage", "name": JOIN["title"],
                  "url": "https://womeninink.com/join/", "description": JOIN["desc"]}),
        join=JOIN, styles=styles, top_countries=TOP_COUNTRIES, countries=COUNTRIES)
