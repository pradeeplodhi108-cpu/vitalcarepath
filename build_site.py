#!/usr/bin/env python3
"""VitalCarePath static site builder (Rasta 1 migration).

Purane URL wahi rakhe hain: /articles/<slug>/, /categories/<slug>/,
/categories/, /articles/, /products/, /about/, /disclosure/, /privacy/, /terms/.
Reads config.json + articles.json, writes public/. No external dependencies.
Build command: python3 build_site.py ; output: public
"""
import base64
import html
import json
import shutil
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "public"
CONFIG = json.loads((ROOT / "config.json").read_text())
SITE = CONFIG["site"].rstrip("/")
NAME = CONFIG["site_name"]
CATS = CONFIG["categories"]
CAT_NAMES = CONFIG["category_names"]
ARTICLES = json.loads((ROOT / "articles.json").read_text())
PINTEREST_TAG = "1dbf7f0b54a878d20582db4a938ba485"
DISCLOSURE = ("Affiliate disclosure: We may receive a commission from vendor links. "
              "These are commercial listings, not treatment recommendations. Ingredients, "
              "safety, effectiveness, and offers have not been independently verified.")

esc = lambda x: html.escape(str(x), quote=True)

CSS = """
:root{--ink:#14231f;--accent:#0b6e5d;--bg:#f2f8f5;--card:#fff;--muted:#5d6f68;--line:#d7e6de}
*{box-sizing:border-box}body{margin:0;font-family:Georgia,'Times New Roman',serif;color:var(--ink);background:var(--bg);line-height:1.65}
a{color:var(--accent)}header{background:#fff;border-bottom:1px solid var(--line)}
.wrap{max-width:1060px;margin:0 auto;padding:0 20px}
.brand{display:flex;justify-content:space-between;align-items:center;padding:18px 0;gap:16px;flex-wrap:wrap}
.logo{font-size:30px;font-weight:bold;color:var(--ink);text-decoration:none}.logo span{color:var(--accent)}
nav{display:flex;gap:14px;flex-wrap:wrap;font-family:Arial,sans-serif;font-size:14px}
nav a{color:var(--ink);text-decoration:none}
.hero{padding:52px 0 30px}.hero h1{font-size:44px;line-height:1.15;margin:0 0 14px}
.hero p{font-size:19px;color:var(--muted);max-width:720px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px;padding:24px 0 48px}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:22px}
.card img{max-width:100%;height:auto;border-radius:12px}
.tag{font-family:Arial,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);font-weight:bold}
.card p{color:var(--muted)}main.article{max-width:760px;margin:0 auto;padding:36px 20px 56px}
main.article h1{font-size:40px;line-height:1.2}.lede{font-size:19px;color:var(--muted)}
.share{display:flex;gap:10px;flex-wrap:wrap;margin:30px 0;font-family:Arial,sans-serif;font-size:14px}
.share a,.share button{border:1px solid var(--line);background:#fff;border-radius:999px;padding:8px 14px;color:var(--ink);text-decoration:none;cursor:pointer}
.notice{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 20px;color:var(--muted);margin:24px 0}
.btn{display:inline-block;background:#c62828;color:#fff;padding:12px 20px;border-radius:999px;text-decoration:none;font-family:Arial,sans-serif;font-weight:bold;text-align:center}.cta{margin:28px 0}.cta .btn{display:block;width:100%}.product-card{border:2px solid #c62828}.product-card img{width:100%}
footer{border-top:1px solid var(--line);background:#fff;padding:28px 0;color:var(--muted);font-family:Arial,sans-serif;font-size:14px}
@media(max-width:640px){.hero h1{font-size:34px}main.article h1{font-size:32px}}
"""


def page(title, description, canonical, body, og_type="website", image=""):
    nav = ('<a href="/categories/">Categories</a><a href="/articles/">Articles</a>'
           '<a href="/products/">Products</a><a href="/about/">About</a>')
    og_img = f'<meta property="og:image" content="{esc(image)}">\n' if image else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="p:domain_verify" content="{PINTEREST_TAG}"/>
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:type" content="{esc(og_type)}">
{og_img}<link rel="stylesheet" href="/style.css">
<link rel="alternate" type="application/rss+xml" title="{esc(NAME)} RSS" href="/rss.xml">
</head>
<body>
<header><div class="wrap brand">
<a class="logo" href="/">Vital<span>Care</span>Path</a>
<nav>{nav}</nav>
</div></header>
{body}
<footer><div class="wrap">
<p>{esc(NAME)} — practical health and wellness guides. General educational information only; not medical advice.</p>
<p><a href="/about/">About</a> · <a href="/disclosure/">Disclosure</a> · <a href="/privacy/">Privacy</a> · <a href="/terms/">Terms</a> · <a href="/rss.xml">RSS</a></p>
</div></footer>
</body>
</html>
"""


def write(rel, content):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def article_url(a):
    return f"{SITE}/articles/{a['slug']}/"


def share_buttons(a):
    url = quote(article_url(a), safe="")
    title = quote(a["title"], safe="")
    links = [
        ("Pinterest", f"https://pinterest.com/pin/create/button/?url={url}&description={title}"),
        ("Facebook", f"https://www.facebook.com/sharer/sharer.php?u={url}"),
        ("WhatsApp", f"https://wa.me/?text={title}%20{url}"),
        ("X", f"https://twitter.com/intent/tweet?text={title}&url={url}"),
        ("Telegram", f"https://t.me/share/url?url={url}&text={title}"),
        ("LinkedIn", f"https://www.linkedin.com/sharing/share-offsite/?url={url}"),
        ("Reddit", f"https://www.reddit.com/submit?url={url}&title={title}"),
        ("Email", f"mailto:?subject={title}&body={url}"),
    ]
    buttons = "".join(
        f'<a href="{esc(href)}" target="_blank" rel="noopener">{esc(label)}</a>'
        for label, href in links)
    buttons += ("<button type=\"button\" onclick=\"navigator.clipboard&&navigator.clipboard.writeText(location.href);this.textContent='Link copied'\">Copy Link</button>"
                "<button type=\"button\" onclick=\"navigator.share?navigator.share({title:document.title,url:location.href}):null\">Share</button>")
    return f'<div class="share" aria-label="Share this article">{buttons}</div>'


UNVERIFIED = {"Top Gut Offer", "Blackout Protocol", "Total Money Magnetism",
              "Mighty-K9 Dog Joint Support"}

def eligible_product(products):
    for p in products or []:
        if p.get("name") not in UNVERIFIED and p.get("link") and p.get("image_url"):
            return p
    return None

def product_description(p):
    text = (f"{p['name']} is listed among VitalCarePath {p.get('label', 'wellness')} "
            "product guides for readers comparing options. Review the official "
            "website for current ingredients, directions, pricing, guarantees, and "
            "terms before deciding. This listing is commercial information, not a "
            "treatment recommendation, and suitability should be discussed with a "
            "qualified healthcare professional, especially when medicines or ongoing "
            "health conditions are involved in your daily routine.")
    return text

def product_cards(products):
    cards = []
    for p in products:
        if p.get("name") in UNVERIFIED or not p.get("link"):
            continue
        img = (f'<p><img src="{esc(p["image_url"])}" alt="{esc(p["name"])} packaging"></p>'
               if p.get("image_url") else "")
        cards.append(
            f'<article class="card product-card">{img}<p class="tag">{esc(p.get("label", ""))}</p>'
            f'<h3>{esc(p["name"])}</h3><p>{esc(product_description(p))}</p>'
            f'<p><a class="btn" href="{esc(p["link"])}" target="_blank" rel="sponsored noopener" data-cta="final-card">Visit Official Website \u2192</a></p></article>')
    return "".join(cards)


def article_body(a):
    cat = a["category_slug"]
    parts = [
        f'<main class="article"><p><a href="/">Home</a> / '
        f'<a href="/categories/{cat}/">{esc(CAT_NAMES.get(cat, a.get("category_name", cat)))}</a> / Article</p>',
        f'<p class="tag">{esc(CAT_NAMES.get(cat, ""))}</p>',
        f"<h1>{esc(a['title'])}</h1>",
        f'<p class="lede">{esc(a.get("intro", ""))}</p>',
        '<p>VitalCarePath editorial guide · Educational content, not medically reviewed</p>',
    ]
    if a.get("image_url"):
        parts.append(f'<p><img src="{esc(a["image_url"])}" alt="{esc(a.get("image_alt", a["title"]))}" '
                     'style="max-width:100%;height:auto;border-radius:16px"></p>')
    product = eligible_product(a.get("products"))
    sections = a.get("sections", [])
    midpoint = max(1, len(sections) // 2) if sections else 0
    for i, section in enumerate(sections):
        parts.append(f"<h2>{esc(section['heading'])}</h2>")
        for para in section.get("paragraphs", []):
            parts.append(f"<p>{esc(para)}</p>")
        if product and i + 1 == midpoint:
            parts.append(f'<div class="notice"><strong>{esc(a.get("disclosure_text") or DISCLOSURE)}</strong></div>')
            parts.append(f'<p class="cta"><a class="btn" href="{esc(product["link"])}" target="_blank" rel="sponsored noopener" data-cta="mid-article">Learn More About This Product \u2192</a></p>')
    if a.get("source_label"):
        parts.append(f'<h2>Sources and further reading</h2><p>{esc(a["source_label"])}</p>')
    parts.append('<p>General education. This guide does not diagnose a condition or '
                 'replace individualized healthcare advice.</p>')
    parts.append(share_buttons(a))
    if product:
        parts.append(f'<div class="notice"><strong>{esc(a.get("disclosure_text") or DISCLOSURE)}</strong></div>')
        parts.append(f'<section class="grid">{product_cards([product])}</section>')
    parts.append("</main>")
    return "".join(parts)


def rss(items, title, link, description):
    now = format_datetime(datetime.now(timezone.utc))
    entries = []
    for a in items:
        media = (f'<media:content url="{esc(a["image_url"])}" medium="image"/>'
                 if a.get("image_url") else "")
        pub = ""
        if a.get("date"):
            from datetime import date as _d
            y,m,dd = map(int, a["date"].split("-"))
            pub = f"<pubDate>{format_datetime(datetime(y,m,dd,12,0,tzinfo=timezone.utc))}</pubDate>"
        entries.append(
            "<item>" + pub +
            f"<title>{esc(a['title'])}</title>"
            f"<link>{esc(article_url(a))}</link>"
            f"<guid>{esc(article_url(a))}</guid>"
            f"<description>{esc(a.get('intro', ''))}</description>"
            f"<category>{esc(CAT_NAMES.get(a['category_slug'], ''))}</category>"
            f"{media}</item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">'
            f"<channel><title>{esc(title)}</title><link>{esc(link)}</link>"
            f"<description>{esc(description)}</description><language>en-us</language>"
            f"<lastBuildDate>{now}</lastBuildDate>{''.join(entries)}</channel></rss>\n")


def card(a):
    img = (f'<p><img src="{esc(a["image_url"])}" alt="{esc(a.get("image_alt", a["title"]))}"></p>'
           if a.get("image_url") else "")
    return (f'<article class="card">{img}<p class="tag">{esc(CAT_NAMES.get(a["category_slug"], ""))}</p>'
            f'<h3><a href="/articles/{a["slug"]}/">{esc(a["title"])}</a></h3>'
            f'<p>{esc(a.get("intro", ""))}</p></article>')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    write("style.css", CSS)
    assets_src = ROOT / "assets"
    if assets_src.exists():
        shutil.copytree(assets_src, OUT / "assets")
    for bundle_file in sorted(ROOT.glob("assets_bundle_*.json")):
        for rel, encoded in json.loads(bundle_file.read_text()).items():
            target = OUT / "assets" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(base64.b64decode(encoded))

    home = ('<div class="wrap"><section class="hero">'
            "<h1>Practical health and wellness guides</h1>"
            "<p>Practical, easy-to-read guidance across oral care, blood sugar, joints, "
            "sleep, digestion, heart, brain, nutrition, and more.</p>"
            f'<div class="notice"><strong>{esc(DISCLOSURE)}</strong></div></section>'
            f'<section class="grid">{"".join(card(a) for a in ARTICLES[:12])}</section></div>')
    write("index.html", page(f"Practical health and wellness guides | {NAME}",
                             "Practical health and wellness guides from VitalCarePath.",
                             SITE + "/", home))

    cat_cards = "".join(
        f'<article class="card"><h3><a href="/categories/{c}/">{esc(CAT_NAMES[c])}</a></h3>'
        f'<p>{sum(1 for a in ARTICLES if a["category_slug"] == c)} articles</p></article>'
        for c in CATS)
    write("categories/index.html",
          page(f"Categories | {NAME}", "Browse VitalCarePath health categories.",
               SITE + "/categories/",
               f'<div class="wrap"><section class="hero"><h1>Categories</h1></section>'
               f'<section class="grid">{cat_cards}</section></div>'))

    write("articles/index.html",
          page(f"Articles | {NAME}", "All VitalCarePath articles.",
               SITE + "/articles/",
               '<div class="wrap"><section class="hero"><h1>Articles</h1></section>'
               f'<section class="grid">{"".join(card(a) for a in ARTICLES)}</section></div>'))

    for a in ARTICLES:
        write(f"articles/{a['slug']}/index.html",
              page(f"{a['title']} | {NAME}", a.get("intro", ""), article_url(a),
                   article_body(a), og_type="article", image=a.get("image_url", "")))

    for cat in CATS:
        items = [a for a in ARTICLES if a["category_slug"] == cat]
        name = CAT_NAMES[cat]
        products, seen = [], set()
        for a in items:
            for p in a.get("products", []):
                if p["name"] not in seen:
                    seen.add(p["name"]); products.append(p)
        body = (f'<div class="wrap"><section class="hero"><h1>{esc(name)}</h1>'
                f'<div class="notice"><strong>{esc(DISCLOSURE)}</strong></div></section>'
                f'<section class="grid">{"".join(card(a) for a in items)}</section>')
        if products:
            body += f'<h2>Related product listings</h2><section class="grid">{product_cards(products)}</section>'
        body += "</div>"
        write(f"categories/{cat}/index.html",
              page(f"{name} | {NAME}", f"Practical {name.lower()} guides from {NAME}.",
                   f"{SITE}/categories/{cat}/", body))
        write(f"categories/{cat}/rss.xml",
              rss(items, f"{NAME} | {name}", f"{SITE}/categories/{cat}/",
                  f"{NAME} articles in {name}"))

    # Main RSS: sabse naye 20 article (sitemap order ke aakhir wale), taaki
    # Pinterest par 160 purane Pin ek saath na jayein.
    write("rss.xml", rss(ARTICLES[-20:], NAME, SITE + "/",
                         f"{NAME} practical health and wellness guides"))

    # Products page: pet hatane ke baad 97 listing products.json se,
    # taaki article se mile 46 product par rukna na pade.
    products_file = ROOT / "products.json"
    if products_file.exists():
        products = json.loads(products_file.read_text())
    else:
        products, seen = [], set()
        for a in ARTICLES:
            for p in a.get("products", []):
                if p["name"] not in seen:
                    seen.add(p["name"]); products.append(p)
    write("products/index.html",
          page(f"Wellness product guide | {NAME}",
               "Browse commercial product listings and learn what to check before considering a purchase.",
               SITE + "/products/",
               '<div class="wrap"><section class="hero"><h1>Wellness product guide</h1>'
               f"<p>Browse {len(products)} commercial product listings and learn what to check "
               "before considering a purchase.</p>"
               '<div class="notice"><strong>Affiliate disclosure: We may earn a commission '
               "through vendor links. These products are not independently tested, verified, "
               "ranked, or recommended as treatments.</strong></div></section>"
               f'<section class="grid">{product_cards(products)}</section></div>'))

    static_pages = {
        "about": ("About VitalCarePath",
                  "VitalCarePath publishes practical health and wellness guides across "
                  "oral care, blood sugar, eye and joint health, sleep, digestion, heart, "
                  "brain, stress, and nutrition. Content is general education and is not "
                  "medically reviewed."),
        "disclosure": ("Affiliate Disclosure", DISCLOSURE),
        "privacy": ("Privacy Policy",
                    "VitalCarePath does not sell personal information. Affiliate links may "
                    "earn a commission at no extra cost to you. If analytics or advertising "
                    "tools are added later, this page will be updated before they are used."),
        "terms": ("Terms of Use",
                  "Content on VitalCarePath is general educational information and is not "
                  "medical, financial, or professional advice. Talk with a qualified "
                  "professional about your own health and circumstances, and seek urgent "
                  "care for emergency symptoms."),
    }
    for slug, (title, text) in static_pages.items():
        body = f'<main class="article"><h1>{esc(title)}</h1><p>{esc(text)}</p></main>'
        write(f"{slug}/index.html",
              page(f"{title} | {NAME}", text[:150], f"{SITE}/{slug}/", body))

    urls = [SITE + "/", SITE + "/categories/", SITE + "/articles/"]
    urls += [f"{SITE}/categories/{c}/" for c in CATS]
    urls += [article_url(a) for a in ARTICLES]
    urls += [SITE + "/products/", SITE + "/about/", SITE + "/disclosure/",
             SITE + "/privacy/", SITE + "/terms/"]
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<url><loc>{esc(u)}</loc></url>" for u in urls)
               + "</urlset>\n")
    write("sitemap.xml", sitemap)
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    print(f"Built {len(ARTICLES)} articles, {len(CATS)} categories, "
          f"{len(products)} products, {len(urls)} sitemap URLs into public/")


if __name__ == "__main__":
    main()
