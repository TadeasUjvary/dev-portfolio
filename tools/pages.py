#!/usr/bin/env python3
"""Generate the static subpages (services, references, blog) from the content below.

Run from the repo root:  python3 tools/pages.py
Output is plain HTML committed to the repo; the site itself has no build step.
Facts about clients come only from their live sites and project READMEs. Do not add
anything a client has not confirmed (prices, years in business, certifications...).
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://tadeas-ujvary.cz"
EMAIL = "taujvyk@gmail.com"
PHONE = "+420723065427"
PHONE_TXT = "+420 723 065 427"
PHONE_SHORT = "723&nbsp;065&nbsp;427"
GITHUB = "https://github.com/TadeasUjvary"
FIRMY = "https://www.firmy.cz/detail/14112439-tadeas-ujvary-karlovy-vary-bohatice.html"
LINKEDIN = "https://www.linkedin.com/in/tadeas-ujvary"
DEVTO = "https://dev.to/tadeasujvary"
BEACON = 'ae2425b2f2ba46db842d1a4968dc9fb4'

# Sitemap lastmod for the hand-written pages. Generated pages carry their own date (UPDATED,
# REFS/ARTICLES "updated"): bump a date only when that page's content or JSON-LD really changes.
HOME_LASTMOD = "2026-12-17"
TERMS_LASTMOD = "2026-11-25"

# Entity nodes repeated on every generated page, because Google does not follow an @id to
# another URL. Keep the values in sync with the JSON-LD in index.html.
WEBSITE = {
    "@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": "Tadeáš Ujváry",
    "alternateName": ["Tadeas Ujvary"],
    "description": "Weby, automatizace a aplikace na míru pro firmy a řemeslníky z celé ČR.",
    "inLanguage": "cs-CZ", "publisher": {"@id": f"{SITE}/#person"},
}
PERSON = {
    "@type": "Person", "@id": f"{SITE}/#person", "name": "Tadeáš Ujváry", "alternateName": "Tadeas Ujvary",
    "givenName": "Tadeáš", "familyName": "Ujváry", "url": f"{SITE}/",
    "image": {"@type": "ImageObject", "url": f"{SITE}/assets/portrait.webp", "width": 1464, "height": 1500,
              "caption": "Tadeáš Ujváry"},
    "jobTitle": "Web developer a designér", "worksFor": {"@id": f"{SITE}/#business"},
    "knowsLanguage": ["cs", "en"], "sameAs": [GITHUB, LINKEDIN, DEVTO, FIRMY],
}
BUSINESS = {
    "@type": "ProfessionalService", "@id": f"{SITE}/#business", "name": "Tadeáš Ujváry",
    "alternateName": "Tadeas Ujvary",
    "description": "Weby, automatizace a aplikace na míru pro firmy a řemeslníky z celé ČR.",
    "url": f"{SITE}/", "image": f"{SITE}/og.png", "logo": f"{SITE}/icon-512.png",
    "telephone": PHONE, "email": EMAIL,
    "identifier": {"@type": "PropertyValue", "propertyID": "IČO", "value": "23468165"},
    "founder": {"@id": f"{SITE}/#person"},
    "address": {"@type": "PostalAddress", "streetAddress": "Dubová 470/5", "addressLocality": "Karlovy Vary",
                "postalCode": "360 04", "addressRegion": "Karlovarský kraj", "addressCountry": "CZ"},
    "areaServed": [{"@type": "Country", "name": "Česko"}, {"@type": "AdministrativeArea", "name": "Karlovarský kraj"}],
    "sameAs": [FIRMY],
}

# Real pixel sizes of images used as og:image and in srcset
IMG_SIZE = {"og.png": (1200, 630), "work-kolotoce.jpg": (1280, 800), "work-extremeline.jpg": (1280, 800),
            "work-msvrchlickeho.jpg": (1280, 800), "work-wilkes.jpg": (1600, 1000),
            "work-oblaca.jpg": (1600, 1000), "work-aivideo.jpg": (1600, 1000)}
OG_ALT = {"og.png": "Tadeáš Ujváry: Vytvořím vám web, automatizaci nebo aplikaci",
          "work-aivideo.jpg": "Před a po: obyčejná fotka hodinek z e-shopu a z ní vytvořený produktový vizuál"}

# Shared page styles, inlined into every generated page (one request less)
PAGE_CSS = (ROOT / "assets" / "page.css").read_text(encoding="utf-8").strip()

PHONE_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
              'stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 '
              '19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 '
              '2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>')

ARROW = ('<svg class="arrow" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" '
         'aria-hidden="true"><path d="M4.5 11.5l7-7M5.5 4.5h6v6"/></svg>')

# ---------------------------------------------------------------- shared data

SERVICES = [
    ("/tvorba-webu", "Tvorba webových stránek", "Od jedné stránky s kontaktem po web, do kterého si přidáváte obsah sami."),
    ("/web-pro-remeslniky", "Web pro řemeslníky", "Co děláte, kam jezdíte a jaké máte číslo. Hned nahoře."),
    ("/redesign-webu", "Redesign webu", "Když máte starý web a nechcete ho nikomu ukazovat."),
    ("/automatizace", "Automatizace a AI", "Poptávky, faktury a e-maily, které už nemusíte přepisovat ručně."),
    ("/aplikace-na-miru", "Aplikace na míru", "Zakázky, nabídky a faktury v telefonu."),
    ("/produktove-fotky-a-videa", "Produktové fotky a videa", "Z obyčejné fotky produktu reklamní fotka nebo video."),
    ("/web-pro-skoly-a-skolky", "Web pro školy a školky", "Jídelníček, akce a dokumenty si škola mění sama."),
    ("/vicejazycny-web", "Vícejazyčný web", "Pro firmy, které mají zákazníky i v zahraničí."),
    ("/tvorba-webu-karlovy-vary", "Tvorba webových stránek Karlovy Vary", "Pro firmy z Varů a okolí. Můžeme se i sejít."),
]

# Last real change of each service, index and about page (sitemap lastmod).
# Seeded from git log (2026-12-13); all bumped on 2026-12-14 for the shared JSON-LD entities.
UPDATED = {
    "/tvorba-webu": "2026-12-17",
    "/web-pro-remeslniky": "2026-12-17",
    "/redesign-webu": "2026-12-17",
    "/automatizace": "2026-12-17",
    "/aplikace-na-miru": "2026-12-17",
    "/produktove-fotky-a-videa": "2026-12-17",
    "/web-pro-skoly-a-skolky": "2026-12-17",
    "/vicejazycny-web": "2026-12-17",
    "/tvorba-webu-karlovy-vary": "2026-12-17",
    "/reference/": "2026-12-17",
    "/blog/": "2026-12-17",
    "/o-mne": "2026-12-17",
}

# ---------------------------------------------------------------- helpers

def nb(text):
    """Glue Czech one-letter prepositions to the next word (same as index.html)."""
    import re
    return re.sub(r"(?<![^\s(„>])([kKsSvVzZoOuUiIaA]) ", r"\1&nbsp;", text)


def block(title, body, cls="prose"):
    return f'<section class="blk wrap line"><h2>{title}</h2><div class="body {cls}">{body}</div></section>'


def link_list(items):
    rows = "".join(f'<li><a href="{u}"><h3>{t}</h3><p>{nb(d)}</p>{ARROW}</a></li>' for u, t, d in items)
    return f'<ul class="list">{rows}</ul>'


def faq_html(faq):
    return '<div class="faq">' + "".join(
        f"<details><summary>{q}</summary><p>{nb(a)}</p></details>" for q, a in faq) + "</div>"


def faq_schema(faq, url):
    import re
    return {
        "@type": "FAQPage", "@id": f"{url}#faq",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}} for q, a in faq],
    }


def webp(name):
    """Pages show the WebP copy; schema and og:image keep the JPG."""
    return name.rsplit(".", 1)[0] + ".webp"


def img_set(name):
    """srcset for a screenshot: the 800px WebP plus the full-size WebP."""
    base = name.rsplit(".", 1)[0]
    return f"/assets/{base}-800.webp 800w, /assets/{webp(name)} {IMG_SIZE[name][0]}w"


def shot_img(name, alt, sizes, extra):
    w, h = IMG_SIZE[name]
    return (f'<img src="/assets/{webp(name)}" srcset="{img_set(name)}" sizes="{sizes}" '
            f'width="{w}" height="{h}" {extra} alt="{alt}">')


def ref_cards(slugs):
    out = []
    for s in slugs:
        r = REFS[s]
        img = shot_img(r["img"], f'Náhled webu {r["name"]}', "(max-width: 860px) 92vw, 400px", 'loading="lazy"')
        out.append(f'<a class="card" href="/reference/{s}"><div class="shot">{img}</div>'
                   f'<h3>{r["name"]}</h3><p>{nb(r["short"])}</p></a>')
    return '<div class="cards">' + "".join(out) + "</div>"


def og_alt(img):
    if img in OG_ALT:
        return OG_ALT[img]
    return next(f"Náhled webu {r['name']}" for r in REFS.values() if r["img"] == img)


def page(*, path, title, desc, h1, lede, crumbs, body, schema, nav=None, meta="", og_type="website", hero_img=None,
         page_type="WebPage", main_entity=None, webpage_extra=None, person=None, published=None, modified=None,
         aside=""):
    url = SITE + path
    crumb_items = [("Domů", "/")] + crumbs
    crumb_html = "".join(
        f'<li><a href="{u}">{t}</a></li>' if i < len(crumb_items) - 1 else f'<li aria-current="page">{t}</li>'
        for i, (t, u) in enumerate(crumb_items))
    webpage = {"@type": page_type, "@id": f"{url}#webpage", "url": url, "name": title, "description": desc,
               "inLanguage": "cs-CZ", "isPartOf": {"@id": f"{SITE}/#website"}}
    # A page about one thing (person, reference) names it as mainEntity instead of the business
    webpage.update({"mainEntity": {"@id": main_entity}} if main_entity else {"about": {"@id": f"{SITE}/#business"}})
    webpage["breadcrumb"] = {"@id": f"{url}#breadcrumb"}
    webpage.update(webpage_extra or {})
    graph = [
        webpage,
        {
            "@type": "BreadcrumbList", "@id": f"{url}#breadcrumb",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t, "item": SITE + u}
                                for i, (t, u) in enumerate(crumb_items)],
        },
    ] + schema + [WEBSITE, person or PERSON, BUSINESS]
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2)
    # Long titles get cut in results; drop the name suffix there (schema keeps the full title)
    short_title = title.removesuffix(" | Tadeáš Ujváry") if len(title) > 60 else title
    img = hero_img or "og.png"
    og_img = f"{SITE}/assets/{img}" if hero_img else f"{SITE}/og.png"
    og_w, og_h = IMG_SIZE[img]
    og_mime = "image/png" if img.endswith(".png") else "image/jpeg"
    og_article = "".join(f'\n  <meta property="article:{k}" content="{v}">'
                         for k, v in (("published_time", published), ("modified_time", modified)) if v)
    head_cls = "head wrap has-aside" if aside else "head wrap"

    def navlink(u, t, opt=False):
        cur = ' aria-current="page"' if nav == u else ""
        cls = ' class="opt"' if opt else ""
        return f'<a href="{u}"{cur}{cls}>{t}</a>'

    footer_services = "".join(f'<li><a href="{u}">{t}</a></li>' for u, t, _ in SERVICES)
    footer_refs = "".join(f'<li><a href="/reference/{s}">{r["name"]}</a></li>' for s, r in REFS.items())
    footer_blog = "".join(f'<li><a href="/blog/{s}">{a["nav"]}</a></li>' for s, a in ARTICLES.items())

    return f"""<!DOCTYPE html>
<html lang="cs">

<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <!-- Generated by tools/pages.py, edit the content there -->
  <title>{html.escape(short_title)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="Tadeáš Ujváry">
  <meta property="og:locale" content="cs_CZ">
  <meta property="og:title" content="{html.escape(short_title)}">
  <meta property="og:description" content="{html.escape(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{og_img}">
  <meta property="og:image:type" content="{og_mime}">
  <meta property="og:image:width" content="{og_w}">
  <meta property="og:image:height" content="{og_h}">
  <meta property="og:image:alt" content="{html.escape(og_alt(img))}">{og_article}
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#F4F3EE" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#121210" media="(prefers-color-scheme: dark)">
  <meta name="color-scheme" content="light dark">
  <link rel="icon" href="/favicon.ico?v=3" sizes="32x32">
  <link rel="icon" href="/favicon.svg?v=3" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png?v=3">
  <link rel="manifest" href="/site.webmanifest">
  <!-- Font served from this domain (no third-party request) -->
  <link rel="preload" href="/assets/fonts/schibsted-grotesk-latin.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="/assets/fonts/schibsted-grotesk-latin-ext.woff2" as="font" type="font/woff2" crossorigin>
  <style>
    @font-face {{ font-family: 'Schibsted Grotesk'; font-style: normal; font-weight: 400 700; font-display: swap; src: url(/assets/fonts/schibsted-grotesk-latin-ext.woff2) format('woff2'); unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF }}
    @font-face {{ font-family: 'Schibsted Grotesk'; font-style: normal; font-weight: 400 700; font-display: swap; src: url(/assets/fonts/schibsted-grotesk-latin.woff2) format('woff2'); unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD }}
    /* assets/page.css, inlined by tools/pages.py */
{PAGE_CSS}
  </style>
  <script type="application/ld+json">
{ld}
  </script>
</head>

<body>
  <a class="skip" href="#obsah">Přejít k obsahu</a>
  <header class="top wrap">
    <a class="name" href="/">Tadeáš Ujváry</a>
    <nav aria-label="Hlavní navigace">
      {navlink("/tvorba-webu", "Služby", True)}
      <a href="/#recenze">Recenze</a>
      {navlink("/reference/", "Reference", True)}
      {navlink("/blog/", "Blog", True)}
      <a class="opt" href="#kontakt">Kontakt</a>
      <a class="tel" href="tel:{PHONE}" aria-label="Zavolat {PHONE_TXT}">{PHONE_ICON}{PHONE_SHORT}</a>
    </nav>
  </header>

  <main id="obsah">
    <nav class="crumbs wrap" aria-label="Drobečková navigace"><ol>{crumb_html}</ol></nav>
    <header class="{head_cls}">
      <h1>{nb(h1)}</h1>
      <p class="lede">{nb(lede)}</p>{f'<p class="meta">{meta}</p>' if meta else ""}{aside}
    </header>
{body}
    <section class="cta wrap line" id="kontakt">
      <h2 class="big">Zavolejte, domluvíme se.</h2>
      <p class="sub">Nebo mi napište pár vět, co potřebujete. Mrknu na to a&nbsp;do 24&nbsp;hodin se vám ozvu.</p>
      <a class="mail ul" href="tel:{PHONE}">{PHONE_SHORT}</a>
      <p class="alt"><a class="ul" href="mailto:{EMAIL}">{EMAIL}</a> &nbsp;·&nbsp; Karlovy Vary a&nbsp;celá ČR</p>
    </section>
  </main>

  <footer>
    <div class="wrap line cols">
      <div><h2>Služby</h2><ul>{footer_services}</ul></div>
      <div><h2><a href="/reference/">Reference</a></h2><ul>{footer_refs}</ul></div>
      <div><h2><a href="/blog/">Blog</a></h2><ul>{footer_blog}</ul></div>
      <div><h2>Tadeáš Ujváry</h2><ul><li><a href="/">Hlavní stránka</a></li><li><a href="/o-mne">O mně</a></li><li><a href="/obchodni-podminky">Obchodní podmínky</a></li><li><a href="{GITHUB}" rel="me noopener" target="_blank">GitHub</a></li><li><a href="{LINKEDIN}" rel="me noopener" target="_blank">LinkedIn</a></li></ul></div>
    </div>
    <address class="wrap legal">© 2026 Tadeáš Ujváry, IČO 23468165, Dubová 470/5, Bohatice, 360 04 Karlovy Vary. Fyzická osoba podnikající dle živnostenského zákona. Neplátce DPH.</address>
  </footer>
  <!-- Cloudflare Web Analytics: cookieless page views, counts real browsers only -->
  <script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "{BEACON}"}}'></script>
</body>

</html>
"""


def service_schema(path, name, desc, service_type):
    return {
        "@type": "Service", "@id": f"{SITE}{path}#service", "name": name, "description": desc,
        "serviceType": service_type, "url": SITE + path,
        "provider": {"@id": f"{SITE}/#business"},
        "areaServed": {"@type": "Country", "name": "Česko"},
        "availableChannel": {"@type": "ServiceChannel", "serviceUrl": SITE + path,
                             "servicePhone": PHONE, "availableLanguage": ["cs", "en"]},
    }

# ---------------------------------------------------------------- references

REFS = {
    "kolotoce-janecek": {
        "name": "Kolotoče Janeček", "img": "work-kolotoce.jpg", "url": "https://www.kolotoce-janecek.cz",
        "short": "Katalog pouťových atrakcí",
        "title": "Kolotoče Janeček: web s katalogem pouťových atrakcí",
        "desc": "Web pro Kolotoče Janeček, kteří jezdí s atrakcemi po celé ČR. Pořadatel si prohlédne atrakce a fotky z akcí a rovnou pošle poptávku.",
        "lede": "Kolotoče Janeček jezdí s atrakcemi na poutě, slavnosti a festivaly po celé republice. Na webu si pořadatel prohlédne, co mu můžou přivézt, a rovnou se ozve.",
        "facts": [("Klient", "Kolotoče Janeček"), ("Obor", "Pouťové atrakce, pronájem na akce"),
                  ("Co jsem dělal", "Návrh, programování, spuštění"), ("Technologie", "HTML, CSS, JavaScript")],
        "task": "<p>Kdo chystá pouť nebo firemní akci, chce vidět atrakce na fotkách a zjistit, jak je objednat. Web měl tyhle dvě věci zvládnout bez dlouhého hledání.</p>",
        "solution": "<p>Atrakce jsou rozdělené na rodinné, adrenalinové a doplňky, třeba skákací hrady nebo cukrovou vatu. U nich jsou fotky z opravdových akcí, které si můžete zvětšit.</p><p>Na webu je i přehled, kam firma jezdí, a odpovědi na to, na co se pořadatelé ptají nejčastěji. Poptávka a telefon jsou hned vedle.</p><p>Fotek je hodně, takže jsem je zmenšil, aby se web rychle načetl i na mobilních datech.</p>",
        "service": "/tvorba-webu", "updated": "2026-12-17",
    },
    "extreme-line": {
        "name": "Extreme Line", "img": "work-extremeline.jpg", "url": "https://extremeline.cz",
        "short": "Výškové práce, web česky a anglicky",
        "title": "Extreme Line: dvojjazyčný web pro výškové práce",
        "desc": "Česko-anglický web pro Extreme Line s.r.o. Firma opravuje fasády a udržuje budovy z lana, bez lešení.",
        "lede": "V Extreme Line opravují fasády a starají se o budovy z lana, bez lešení. Web mají v češtině i angličtině.",
        "facts": [("Klient", "Extreme Line s.r.o."), ("Obor", "Výškové práce, lanový přístup"),
                  ("Jazyky webu", "Čeština, angličtina"), ("Co jsem dělal", "Návrh, programování, spuštění")],
        "task": "<p>Spousta lidí netuší, že se fasáda dá opravit z lana. Web to musel nejdřív vysvětlit a pak ukázat, co všechno firma dělá. A to správci domu v Česku i klientovi ze zahraničí.</p>",
        "solution": "<p>Na webu je srovnání lana s lešením a plošinou, aby bylo vidět, kdy se která možnost vyplatí. Pod ním je osm služeb, od oprav fasád a spár přes mytí oken po kontrolu střešních kotev.</p><p>Jazyk si přepnete na každé stránce a tlačítko pro poptávku máte pořád po ruce. Tmavý vzhled jsem zvolil, protože k práci ve výškách sedí.</p>",
        "service": "/web-pro-remeslniky", "updated": "2026-12-17",
    },
    "ms-vrchlickeho": {
        "name": "MŠ Vrchlického", "img": "work-msvrchlickeho.jpg", "url": "https://msvrchlickeho80.cz",
        "short": "Web školky v Sokolově",
        "title": "MŠ Vrchlického Sokolov: nový web školky s administrací",
        "desc": "Nový web Mateřské školy Sokolov, Vrchlického 80. Přechod z Webnode na vlastní web, ve kterém si školka sama mění jídelníček, akce a dokumenty.",
        "lede": "Školka v Sokolově měla web na Webnode a špatně se v něm hledalo. Udělal jsem jí nový a jídelníček, akce i aktuality si tam teď dává sama.",
        "facts": [("Klient", "Mateřská škola Sokolov, Vrchlického 80"), ("Zakázka", "Nový web místo Webnode"),
                  ("Rozsah", "11 stránek a administrace"), ("Technologie", "HTML, Cloudflare Workers a R2")],
        "task": "<p>Rodiče na web chodí pro jídelníček, akce, zápis a dokumenty. Školka si zase chtěla obsah měnit sama a nikoho kvůli tomu neprosit.</p>",
        "solution": "<p>To, co rodiče hledají nejčastěji, je hned na úvodní stránce: jídelníček, kalendář akcí a zápis. Zbytek je rozdělený do jedenácti stránek.</p><p>Ke správě jsem školce napsal vlastní administraci. Dá se v ní změnit jídelníček i s fotkami jídel, akce, aktuality a dokumenty. Každé uložení se zálohuje, takže když někdo něco omylem smaže, dá se to vrátit.</p><p>Texty, fotky a dokumenty ze starého webu jsem přenesl. Písma běží přímo z webu a nestahují se od Googlu.</p>",
        "service": "/redesign-webu", "updated": "2026-12-17",
    },
    "plynoservis-wilkes": {
        "name": "Plynoservis Wilkes", "img": "work-wilkes.jpg", "url": "https://plynoservis-wilkes.cz",
        "short": "Servis plynových kotlů",
        "title": "Plynoservis Wilkes: web servisu plynových kotlů",
        "desc": "Web pro Plynoservis Petr Wilkes, servis a opravy plynových kotlů v okolí Poděbrad, Nymburka, Kolína a v Praze.",
        "lede": "Petr Wilkes opravuje plynové kotle na Poděbradsku, Nymbursku, Kolínsku a v Praze. Když někomu přestane topit kotel, chce hlavně telefonní číslo, takže ho na webu najde hned.",
        "facts": [("Klient", "Plynoservis Petr Wilkes, Poděbrady"), ("Obor", "Servis, opravy a montáže plynových spotřebičů"),
                  ("Co jsem dělal", "Návrh, programování, spuštění"), ("Technologie", "Next.js na Cloudflare")],
        "task": "<p>Kdo hledá servis kotle, většinou spěchá. Potřebuje vědět, jestli Wilkes dělá jeho značku, jestli k němu dojede a na jaké číslo má zavolat.</p>",
        "solution": "<p>Všechno je na jedné stránce. Telefon je v hlavičce, v úvodu i v kontaktu a na mobilu na něj stačí klepnout.</p><p>Hned nahoře jsou značky, na které má servis autorizaci: Vaillant, Protherm, Viessmann, Bosch a Junkers. A taky města, kam jezdí.</p><p>Formulář připraví zprávu a otevře ji zákazníkovi v jeho e-mailu, takže se poptávka nikde neztratí. Na web jsme dali jen údaje, které nám pan Wilkes potvrdil.</p>",
        "service": "/web-pro-remeslniky", "updated": "2026-12-17",
    },
    "oblaca": {
        "name": "Oblaca", "img": "work-oblaca.jpg", "url": "https://oblaca-navrh.mrakodrap.workers.dev",
        "short": "Obchodní firma, web ve čtyřech jazycích",
        "title": "Oblaca: čtyřjazyčný web s administrací zboží",
        "desc": "Web pro obchodní firmu Oblaca s.r.o. v češtině, angličtině, němčině a polštině. Nabídku a poptávku zboží si firma mění sama.",
        "lede": "Oblaca nakupuje a prodává zboží po celém světě. Nabídka se jim pořád mění, proto si ji na webu upravují sami, a to ve čtyřech jazycích.",
        "facts": [("Klient", "Oblaca s.r.o."), ("Obor", "Mezinárodní obchod"),
                  ("Jazyky webu", "Čeština, angličtina, němčina, polština"), ("Co jsem dělal", "Návrh, programování, administrace")],
        "task": "<p>Kdyby mi museli psát kvůli každé nové položce, web by byl pořád pozadu. Potřebovali ho mít pod kontrolou sami a obchodní partneři mu museli rozumět i v zahraničí.</p>",
        "solution": "<p>Na webu je zvlášť to, co firma zrovna prodává, a to, co shání. U každé položky je stav, balení, původ a fotky. Zboží přidávají, upravují a mažou v administraci, kterou jsem k webu napsal.</p><p>Košík ani registrace tu nejsou. Kdo má o zboží zájem, rovnou napíše.</p>",
        "service": "/tvorba-webu", "updated": "2026-12-17",
    },
}


def build_reference(slug, r):
    path = f"/reference/{slug}"
    facts = "".join(f"<div><dt>{k}</dt><dd>{nb(v)}</dd></div>" for k, v in r["facts"])
    host = r["url"].split("//")[1].removeprefix("www.")
    facts += f'<div><dt>Web</dt><dd><a class="ul" href="{r["url"]}" target="_blank" rel="noopener">{host} ↗</a></dd></div>'
    keys = list(REFS)
    i = keys.index(slug)
    others = (keys[i + 1:] + keys[:i])[:3]  # rotate so every reference gets linked
    svc = next(s for s in SERVICES if s[0] == r["service"])
    hero = shot_img(r["img"], f'Úvodní stránka webu {r["name"]}', "(max-width: 1360px) 92vw, 1248px",
                    'fetchpriority="high"')
    body = (f'<div class="wrap hero-shot"><div class="shot">{hero}</div></div>'
            + block("Projekt", f'<dl class="facts">{facts}</dl>', "")
            + block("Co bylo potřeba", nb(r["task"]))
            + block("Co jsem udělal", nb(r["solution"]))
            + block("Podobná služba", link_list([svc]), "")
            + block("Další reference", ref_cards(others), ""))
    langs = dict(r["facts"]).get("Jazyky webu", "")
    codes = [c for word, c in (("čeština", "cs"), ("angličtina", "en"), ("němčina", "de"), ("polština", "pl"))
             if word in langs.lower()] or ["cs"]
    schema = [{
        "@type": "CreativeWork", "@id": f"{SITE}{path}#work", "name": r["name"], "description": r["short"],
        "url": r["url"], "image": f"{SITE}/assets/{r['img']}", "inLanguage": codes,
        "creator": {"@id": f"{SITE}/#person"}, "mainEntityOfPage": {"@id": f"{SITE}{path}#webpage"},
    }]
    return path, page(path=path, title=f"{r['title']} | Tadeáš Ujváry", desc=r["desc"], h1=r["title"],
                      lede=r["lede"], crumbs=[("Reference", "/reference/"), (r["name"], path)],
                      body=body, schema=schema, nav="/reference/", hero_img=r["img"],
                      main_entity=f"{SITE}{path}#work"), r["updated"]


def build_reference_index():
    path = "/reference/"
    desc = "Weby, které jsem dělal pro klienty: servis kotlů, výškové práce, kolotoče, školka a obchodní firma. U každého píšu, co bylo potřeba a jak to dopadlo."
    body = (block("Weby pro klienty", ref_cards(list(REFS)), "")
            + block("Fotky, videa a kampaně",
                    "<p>Dělám i produktové fotky a videa pro e-shopy. Pro koho, je na stránce "
                    "<a href=\"/produktove-fotky-a-videa\">Produktové fotky a videa</a>.</p>"))
    parts = {"hasPart": [{"@id": f"{SITE}/reference/{s}#work"} for s in REFS]}
    return path, page(path=path, title="Reference: weby pro firmy | Tadeáš Ujváry", desc=desc,
                      h1="Reference: weby pro firmy",
                      lede="Pět webů, které jsem navrhl a naprogramoval. U každého píšu, co klient potřeboval a co jsem s tím udělal.",
                      crumbs=[("Reference", path)], body=body, schema=[], nav="/reference/",
                      page_type="CollectionPage", webpage_extra=parts), UPDATED[path]

# ---------------------------------------------------------------- services

def build_services():
    out = []

    # 1. tvorba webu
    path = "/tvorba-webu"
    faq = [
        ("Děláte weby i mimo Karlovarský kraj?", "Ano, po celé republice. Většinu věcí vyřešíme po telefonu a e-mailem. Třeba Plynoservis Wilkes je z Poděbrad."),
        ("Proč nepoužíváte WordPress?", "Většina menších firem ho nepotřebuje. Musí se pořád aktualizovat a načítá spoustu věcí, které na webu nevyužijete. Když chcete psát hodně článků a má na webu pracovat víc lidí, smysl dává. Rozepsal jsem to v článku <a href=\"/blog/web-na-miru-nebo-wordpress\">Web na míru, nebo WordPress?</a>"),
        ("Budu si moct web upravovat sám?", "Ano, když budete chtít. Udělám vám administraci na to, co se opravdu mění, třeba aktuality nebo nabídku zboží. Školka v Sokolově si takhle sama mění jídelníček a akce."),
        ("Kolik web stojí?", "Záleží na tom, jak velká je firma, co má web umět, jestli chcete administraci a jestli to spěchá. Zavolejte mi a řekneme si to. Návrh je zdarma a pevnou cenu znáte dopředu. Co s ní hýbe, je v článku <a href=\"/blog/co-ovlivnuje-cenu-webu\">Co ovlivňuje cenu webu</a>."),
        ("Vyřešíte i doménu a Google?", "Ano. Web spustím na vaší doméně a přihlásím ho do Googlu a Seznamu."),
    ]
    desc = "Tvorba webových stránek na míru pro firmy a živnostníky z celé ČR. Web navrhnu, naprogramuju a spustím. Celou dobu to řešíte přímo se mnou."
    body = (block("Co za to máte", nb("<p>Web, který se rychle načte a dobře se ovládá na mobilu. Nejdřív vám ukážu návrh a programovat začnu, až se na něm shodneme.</p><p>Pokud si chcete obsah měnit sami, udělám k webu administraci. Zvládnu i víc jazyků, zatím jsem dělal weby ve dvou a ve čtyřech.</p><p>Web pak spustím na vaší doméně a přihlásím ho do Googlu a Seznamu. Návštěvnost měřím bez cookies, takže na vás nebude vyskakovat lišta se souhlasem.</p>"))
            + block("Jak to probíhá", nb("<ol><li>Zavoláte mi, nebo se ozvu já. Řeknete mi, co děláte a co od webu potřebujete.</li><li>Připravím návrh, jak by web mohl vypadat. Je zdarma.</li><li>Návrh společně doladíme a zaplatíte polovinu ceny.</li><li>Web dodělám a spustím na vaší doméně. Zbytek zaplatíte až potom.</li></ol>"))
            + block("Pro koho dělám", nb("<p>Jsem z Karlových Varů, ale klienty mám po celé republice. Kolotoče Janeček jezdí po celém Česku, Plynoservis Wilkes je z Poděbrad a Oblaca obchoduje se zahraničím. Potkat se kvůli tomu nemusíme.</p>"))
            + block("Co od vás budu potřebovat", nb("<p>Pár vět o firmě, texty třeba jen v bodech, fotky z práce, logo a přístup k doméně. Když něco nemáte, doplníme to cestou. Celý seznam je v článku <a href=\"/blog/co-pripravit-pred-tvorbou-webu\">Co si připravit, než si objednáte web</a>.</p>"))
            + block("Platba a připomínky", nb("<p>Cenu víte dopředu z nabídky. Na začátku můžu chtít zálohu, zpravidla nejvýš polovinu, a zbytek platíte po předání webu. Faktury mají zpravidla splatnost 14 dní. V ceně jsou zpravidla dvě kola připomínek.</p>"))
            + block("Jak dlouho to trvá", nb("<p>Termín vám napíšu do nabídky. Když podklady přijdou později, o tu dobu se posune.</p>"))
            + block("Po spuštění", nb("<p>Když budete chtít, o web se budu dál starat a udělám drobné úpravy. Doména zůstává vaše. Na co si u ní dát pozor, jsem sepsal v článku <a href=\"/blog/domena-a-hosting\">Doména a hosting: co si pohlídat</a>.</p>"))
            + block("Reference", ref_cards(["kolotoce-janecek", "extreme-line", "oblaca"]) + '<p style="margin-top:28px"><a class="ul" href="/reference/">Všechny reference</a></p>', "")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Tvorba webových stránek na míru", desc, "Tvorba webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Tvorba webových stránek na míru pro firmy | Tadeáš Ujváry", desc=desc,
                           h1="Vytvořím vám webové stránky na míru",
                           lede="Web vám navrhnu, naprogramuju a spustím na vaší doméně. Celou dobu to řešíte se mnou, ať jste z Varů, nebo z druhého konce republiky.",
                           crumbs=[("Tvorba webových stránek", path)], body=body, schema=schema, nav=path)))

    # 2. web pro remeslniky
    path = "/web-pro-remeslniky"
    faq = [
        ("Nemám dobré fotky, nevadí to?", "Nevadí. Pošlete, co máte v telefonu, já z toho něco vyberu a upravím. I obyčejná fotka z vaší práce je lepší než koupená z fotobanky."),
        ("Potřebuju web, když mám Facebook?", "Facebook nemá zdaleka takový dosah. Většina lidí nejdřív hledá na Googlu a na Facebook jde až potom. Web vám navíc funguje jako portfolio, které si kdokoliv najde."),
        ("Najdou mě i v jiných městech, než kde sídlím?", "Můžou. Na webu musí být napsané, kam jezdíte, a pomůže vyplněný profil na Googlu a na Firmy.cz. S obojím vám poradím."),
    ]
    desc = "Weby pro řemeslníky, servisy a stavební firmy z celé ČR. Zákazník hned uvidí, co děláte, kam jezdíte a kam má zavolat."
    body = (block("Co na web dát", nb("<p>Telefon úplně nahoru, aby na něj na mobilu stačilo klepnout. Hned vedle to, co děláte a kam jezdíte. Většina lidí víc číst nebude.</p><p>Pod to patří seznam prací a fotky z vašich zakázek. Klidně z telefonu, hlavně ať jsou vaše. Pokud máte autorizaci nebo certifikát, dáme ho tam taky. Věci, které nejsou pravda, na web nepíšu.</p><p>Celý seznam najdete v článku <a href=\"/blog/co-ma-mit-web-remeslnika\">Co má mít web řemeslníka</a>.</p>"))
            + block("Weby, které už běží", nb("<h3>Plynoservis Wilkes</h3><p>Servis plynových kotlů na Poděbradsku, Nymbursku, Kolínsku a v Praze. Nahoře je telefon a značky, na které má servis autorizaci. <a href=\"/reference/plynoservis-wilkes\">Víc o webu</a></p><h3>Extreme Line</h3><p>Opravy fasád a další práce z lana. Web je česky a anglicky a vysvětluje, kdy se lano vyplatí víc než lešení. <a href=\"/reference/extreme-line\">Víc o webu</a></p><h3>Kolotoče Janeček</h3><p>Atrakce na poutě a slavnosti po celé ČR. Pořadatel si je prohlédne na fotkách a pošle poptávku. <a href=\"/reference/kolotoce-janecek\">Víc o webu</a></p>"))
            + block("Aby vás našli na Googlu", nb("<p>Web přihlásím do Googlu a Seznamu a napíšu do něj, co děláte a ve kterých městech. U řemesel ale hodně lidí vybírá rovnou z mapy, takže je stejně důležitý i firemní profil na Googlu a zápis na Firmy.cz. Obojí je zdarma a ukážu vám, jak je vyplnit.</p>"))
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Web pro řemeslníky a servisní firmy", desc, "Tvorba webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Web pro řemeslníky a servisní firmy | Tadeáš Ujváry", desc=desc,
                           h1="Vytvořím web pro řemeslníky a servisní firmy",
                           lede="Když někomu teče voda nebo netopí kotel, nebude si číst o vaší firemní filozofii. Chce vědět, jestli to opravíte, jestli přijedete a jaké máte číslo.",
                           crumbs=[("Web pro řemeslníky", path)], body=body, schema=schema, nav="/tvorba-webu")))

    # 3. redesign
    path = "/redesign-webu"
    faq = [
        ("Nepřijdu o pozice na Googlu?", "Když se to udělá pořádně, neměli byste. Staré adresy přesměruju na nové a nový web znovu přihlásím do Googlu a Seznamu."),
        ("Musím dodat nové texty a fotky?", "Nemusíte. Vezmu, co je na starém webu, a texty trochu učešu. Když máte nové fotky, jen dobře."),
        ("Co bude se starým webem?", "Poběží, dokud nový neschválíte. Pak přepnu doménu a lidi uvidí rovnou ten nový."),
    ]
    desc = "Nový web místo starého WordPressu, Webnode nebo Wixu. Texty a fotky přenesu, staré adresy přesměruju a web spustím na stejné doméně."
    body = (block("Kdy do toho jít", nb("<ul><li>Na mobilu se web načítá dlouho nebo se v něm nedá číst.</li><li>Nechcete ho posílat zákazníkům, protože vypadá staře.</li><li>Bojíte se na něco sáhnout, aby se to nerozbilo.</li><li>Platíte za stavebnici a stejně v ní nejde udělat, co chcete.</li><li>Lidé na web chodí, ale nikdo se neozve.</li></ul>"))
            + block("Jak to udělám", nb("<p>Projdu starý web a sepíšu, co na něm je. Rozmyslím, co kam patří, a připravím nový vzhled. Texty přenesu a zkrátím, kde jsou zbytečně dlouhé.</p><p>Staré adresy přesměruju na nové, aby fungovaly odkazy, které na vás vedou odjinud. Nový web pak spustím na stejné doméně.</p>"))
            + block("Z Webnode na vlastní web", nb("<p>Tohle jsem dělal pro Mateřskou školu Sokolov, Vrchlického 80. Nový web má 11 stránek a školka si v něm sama mění jídelníček, akce, aktuality i dokumenty. Ze starého webu jsme nic neztratili. <a href=\"/reference/ms-vrchlickeho\">Víc o webu školky</a></p>"))
            + block("Jen přestěhovat", "<p>Někdy vzhled stačí a web potřebuje jen lepší místo. Firmě ATP HEAT jsem web přestěhoval na nový hosting, zkontroloval zabezpečení a převedl ho na aktuální PHP. Jednatel k tomu napsal:</p><figure class=\"quote\"><blockquote><p>„Odezvu webu zkrátil z přibližně 2 sekund na necelou desetinu. Celý přesun proběhl bez výpadku webu i pošty. Oceňuji, že každý krok srozumitelně vysvětlil, hlídal bezpečnost přístupů a na závěr předal přehlednou dokumentaci. Spolupráci můžu doporučit.“</p></blockquote><figcaption><span><b>Tomáš Prantl</b>, jednatel, ATP HEAT s.r.o.</span></figcaption></figure>")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Redesign webu", desc, "Redesign webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Redesign webu a přechod z WordPressu nebo stavebnice | Tadeáš Ujváry", desc=desc,
                           h1="Předělám vám starý web",
                           lede="Máte web, který byste nejradši nikomu neukazovali? Udělám vám nový. Texty, fotky i adresu si necháte.",
                           crumbs=[("Redesign webu", path)], body=body, schema=schema, nav="/tvorba-webu")))

    # 4. automatizace
    path = "/automatizace"
    faq = [
        ("Co je n8n?", "Program, který propojuje jiné programy. Když přijde poptávka, zapíše ji do tabulky a pošle vám zprávu. Podobně funguje Zapier nebo Make, ale n8n může běžet na vašem serveru a data tak zůstanou u vás."),
        ("Nahradí AI lidi ve firmě?", "Ne. Roztřídí e-maily, připraví odpověď nebo opíše údaje z faktury. Zkontrolovat a odeslat to musí pořád člověk."),
        ("Jak poznám, jestli se to vyplatí?", "Řekněte mi, co děláte pořád dokola a kolik času to zabere. Když se to nevyplatí, řeknu vám to."),
    ]
    desc = "Automatizace pro firmy přes n8n a AI. Poptávky, e-maily, faktury a tabulky propojím tak, abyste je nemuseli přepisovat ručně."
    body = (block("Co se dá zautomatizovat", nb("<ul><li>Poptávka z webu se sama zapíše do tabulky a vám pípne telefon.</li><li>AI projde příchozí e-maily a na ty běžné připraví odpověď. Vy ji zkontrolujete a pošlete.</li><li>Faktury z e-mailu se uloží do správné složky a částky se přepíšou do tabulky.</li><li>Popisky do e-shopu napíše AI podle parametrů produktu a vy je jen projdete.</li></ul>"))
            + block("V čem to dělám", nb("<p>Většinou v n8n. Napojím na něj e-mail, Google tabulky, CRM nebo AI. Když to nestačí, napíšu vlastní aplikaci v Next.js, která běží na Cloudflare.</p>"))
            + block("Kde to sám používám", nb("<p>Na AI a automatizacích stojí i moje vlastní projekty. MyLeady hlídá inzeráty lidí, kteří prodávají nemovitost sami, a připraví makléři zprávu. CopyCzech píše popisky produktů pro české e-shopy a zvládne i hromadné feedy pro Heureku a Zboží.cz.</p>"))
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Automatizace a AI pro firmy", desc, "Automatizace podnikových procesů"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Automatizace pro firmy přes n8n a AI | Tadeáš Ujváry", desc=desc,
                           h1="Vytvořím vám automatizaci na míru",
                           lede="Přepisujete poptávky z e-mailu do tabulky nebo každý měsíc stahujete stejné faktury? Nastavím to tak, aby se to dělalo samo.",
                           crumbs=[("Automatizace a AI", path)], body=body, schema=schema, nav="/tvorba-webu")))

    # 4b. aplikace na miru
    path = "/aplikace-na-miru"
    faq = [
        ("Kolik aplikace stojí?", "Podle toho, co má umět. Zavoláme si a pak vám pošlu nabídku s cenou. Dá se začít něčím malým a zbytek přidat později."),
        ("Musím si něco instalovat?", "Ne, běží v prohlížeči na mobilu i v počítači. Na telefonu si ji přidáte na plochu a otevíráte ji jako každou jinou aplikaci."),
        ("Komu patří data?", "Vám. Zálohují se a kdykoliv si je stáhnete, třeba do Excelu."),
        ("Je to jen pro řemeslníky?", "Není. Hodí se i pro salon, autoservis, úklidovou firmu nebo kancelář. Prostě tam, kde se dnes něco píše do sešitu nebo do Excelu."),
        ("Už mám fakturační program. Musím ho opustit?", "Nemusíte. Aplikaci na něj většinou jde napojit. A pokud vám stačí jen faktury, vezměte si Fakturoid nebo iDoklad, vlastní aplikaci nepotřebujete."),
    ]
    desc = "Aplikace na míru pro řemeslníky a malé firmy. Zakázky, nabídky, faktury, fotky a připomínky servisů v telefonu i v počítači."
    body = (block("Co v ní může být", nb("<p>Třeba nabídky a faktury. U zákazníka naklikáte práci a materiál, přidáte fotky a pošlete mu PDF. Když souhlasí, z nabídky uděláte fakturu.</p><p>Nebo zakázky: adresa, kontakt, poznámky a fotky před a po, ať to nehledáte ve WhatsAppu. Aplikace vám může připomenout, komu končí revize, kdo ještě neodpověděl na nabídku a kdo nezaplatil.</p><p>Když máte lidi v terénu, každý uvidí svoje zakázky na den a zapíše si k nim hodiny a materiál. Dá se přidat i sklad nebo objednávky z webu.</p><p>Všechno najednou ale skoro nikdo nepotřebuje.</p>"))
            + block("Proč nekoupit hotový program", nb("<p>Klidně ho kupte, pokud vám sedne. Vlastní aplikace dává smysl, když v hotovém programu používáte pět věcí ze sta a ta, kterou opravdu potřebujete, v něm chybí. Tady si sami řeknete, co v ní bude a jak se to bude jmenovat.</p>"))
            + block("Jak to probíhá", nb("<ol><li>Zavoláme si nebo se sejdeme a ukážete mi, jak to děláte teď.</li><li>Nakreslím obrazovky a pošlu vám klikací návrh do telefonu.</li><li>Udělám první verzi s tím nejdůležitějším a vyzkoušíte ji při práci.</li><li>Co vadí, opravíme. Co chybí, přidáme.</li></ol>"))
            + block("V čem to dělám", nb("<p>Aplikace píšu v Next.js, data jsou v Supabase a všechno běží na Cloudflare. Dostane se do ní jen ten, koho tam pustíte. Když je potřeba něco posílat nebo přepisovat automaticky, napojím ji na <a href=\"/automatizace\">n8n</a>.</p>"))
            + block("Moje vlastní aplikace", nb("<p>MyLeady je pro realitní makléře. Hlídá inzeráty lidí, kteří prodávají sami, a připraví jim zprávu. CopyCzech píše popisky produktů pro české e-shopy.</p>"))
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Aplikace na míru pro řemeslníky a malé firmy", desc, "Vývoj softwaru na míru"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Aplikace na míru pro řemeslníky a malé firmy | Tadeáš Ujváry", desc=desc,
                           h1="Vytvořím vám aplikaci na míru",
                           lede="Zakázky v sešitě, fotky ve WhatsAppu a faktury v Excelu? Dám vám to do jedné aplikace, kterou máte v telefonu.",
                           crumbs=[("Aplikace na míru", path)], body=body, schema=schema, nav="/tvorba-webu")))

    # 5. produktove fotky a videa
    path = "/produktove-fotky-a-videa"
    faq = [
        ("Co od vás potřebuju?", "Fotku produktu. Stačí z telefonu na světlém pozadí, hlavně ať je ostrá."),
        ("Kam se videa hodí?", "Na Instagram, Facebook i TikTok a do reklam na Metě a Googlu. Připravím je ve formátech, které potřebujete."),
        ("Je to AI?", "Ano. Vychází to ale z fotky vašeho skutečného produktu. Ten zůstává stejný, AI dělá scénu kolem něj."),
    ]
    desc = "Produktové fotky a videa pro e-shopy a sociální sítě. Pošlete obyčejnou fotku produktu a udělám z ní reklamní fotku nebo video."
    body = (block("Co pro vás udělám", nb("<p>Fotky do e-shopu a na web, krátká videa na sítě a bannery do reklam na Metě a Googlu. Kvůli focení nemusíte nikam jezdit ani nic posílat, pracuju z fotky, kterou už máte.</p><p>Ukázky jsou na webu <a href=\"https://ujvary-studio.mrakodrap.workers.dev\" target=\"_blank\" rel=\"noopener\">Ujváry Studio</a>.</p>"))
            + block("Pro koho jsem to dělal", "<p>Dr. Jungle, Auto Stojčín, FRUWE, Jsemfit.cz a Vitestin (NATURA IMUNECO).</p>")
            + block("Co říká klient", "<p>Auto Stojčín prodává minibagry a mininakladače značky HYSOONEX a dělám pro ně produktové fotky. Ředitel napsal:</p><figure class=\"quote\"><blockquote><p>„Musím konstatovat, že spolupráce probíhá perfektně. Úroveň odvedené práce je suprová, domluva parádní – je třeba si vždy říci přesně, co je třeba udělat, a ceny jsou rozumné. Takovou spolupráci bych doporučil všem.“</p></blockquote><figcaption><span><b>Petr Slouka</b>, ředitel, Auto Stojčín s.r.o.</span></figcaption></figure>")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Produktové fotky a videa", desc, "Produktová fotografie a video"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Produktové fotky a videa pro e-shopy bez fotostudia | Tadeáš Ujváry", desc=desc,
                           h1="Vytvořím vám produktové fotky a videa",
                           lede="Pošlete mi obyčejnou fotku produktu, klidně z telefonu. Udělám z ní reklamní fotku nebo krátké video.",
                           crumbs=[("Produktové fotky a videa", path)], body=body, schema=schema, nav="/tvorba-webu",
                           hero_img="work-aivideo.jpg")))

    # 6. web pro skoly a skolky
    path = "/web-pro-skoly-a-skolky"
    faq = [
        ("Zvládneme se o web starat sami?", "Ano. V administraci je jen to, co opravdu měníte: jídelníček, akce, aktuality a dokumenty. Vyplníte políčka a uložíte."),
        ("Máme web na Webnode. Přijdeme o obsah?", "Nepřijdete. Texty, fotky i dokumenty přenesu. Stejně jsem to dělal pro Mateřskou školu Sokolov, Vrchlického 80."),
        ("Co když něco omylem smažeme?", "Web MŠ Vrchlického si při každém uložení udělá zálohu, takže jde vrátit starší verze. Můžu to tak nastavit i vám."),
        ("Bude na webu cookie lišta?", "Nebude potřeba. Návštěvnost měřím bez cookies a písma jsou uložená přímo na webu."),
    ]
    desc = "Web pro mateřskou nebo základní školu. Rodiče najdou jídelníček, akce a dokumenty bez hledání a škola si obsah mění sama."
    body = (block("Pro co rodiče na web chodí", nb("<p>Většinou pro jednu věc a mají na to minutu. Co je tento týden k obědu. Kdy je besídka, výlet nebo ředitelské volno. Kde je přihláška a na koho zavolat.</p><p>Proto tyhle věci dávám hned na úvodní stránku.</p>"))
            + block("Co to znamená pro školu", nb("<p>Jídelníček, akce, aktuality a dokumenty si měníte sami a nemusíte kvůli tomu nikomu volat. Při každém uložení se udělá záloha, takže se není čeho bát.</p><p>Web funguje dobře na mobilu, protože odtamtud na něj rodiče chodí nejčastěji.</p>"))
            + block("Jak to vypadá v Sokolově", nb("<p>Mateřská škola Sokolov, Vrchlického 80 měla web na Webnode a rodiče v něm těžko něco hledali. Nový má 11 stránek a na úvodu jídelníček, kalendář akcí a zápis.</p><p>Jídelníček si školka vyplňuje sama i s fotkami jídel. Všechno ze starého webu se přeneslo. <a href=\"/reference/ms-vrchlickeho\">Víc o webu školky</a></p>"))
            + block("Jak přechod probíhá", nb("<ol><li>Projdu váš současný web a sepíšu, co na něm je.</li><li>Připravím návrh a společně ho doladíme.</li><li>Přenesu texty, fotky a dokumenty.</li><li>Pošlu vám odkaz na hotový web a ukážu, jak se v něm mění obsah.</li><li>Přepnu doménu. Do té doby běží starý web.</li></ol>"))
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Web pro školy a školky", desc, "Tvorba webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Web pro školy a mateřské školy s administrací | Tadeáš Ujváry", desc=desc,
                           h1="Vytvořím web pro vaši školu nebo školku",
                           lede="Rodič chce vědět, co je k obědu a kdy je besídka. Na webu to najde hned a vy to tam zvládnete dát bez ajťáka.",
                           crumbs=[("Web pro školy a školky", path)], body=body, schema=schema, nav="/tvorba-webu",
                           hero_img="work-msvrchlickeho.jpg")))

    # 7. vicejazycny web
    path = "/vicejazycny-web"
    faq = [
        ("Kolik jazyků může web mít?", "Kolik potřebujete. Extreme Line má dva, Oblaca čtyři: češtinu, angličtinu, němčinu a polštinu."),
        ("Přeložíte i texty?", "Do angličtiny ano. Na další jazyky je lepší překladatel nebo rodilý mluvčí. Hotové texty pak na web dám."),
        ("Nestačí, že si stránku přeloží prohlížeč?", "Přečíst se to dá, ale odborná slova bývají špatně. A Google přeloženou stránku v cizím jazyce nenabídne, protože pro něj neexistuje."),
        ("Najdou mě lidé v zahraničí?", "Mají šanci, když má každý jazyk svoji adresu a vyhledávač ví, které stránky k sobě patří. U Extreme Line je to tak nastavené pro češtinu i angličtinu."),
    ]
    desc = "Web ve dvou a více jazycích pro firmy se zákazníky v zahraničí. Každý jazyk má vlastní adresu, aby ho našel i Google v cizině."
    body = (block("Kdy se to vyplatí", nb("<p>Když vám zákazníci píšou anglicky nebo německy. Když jste u hranic a jezdí k vám lidé z Německa nebo Polska. Nebo když chcete dělat pro zahraniční firmu a ona si vás nejdřív najde na internetu.</p>"))
            + block("Jak to dělám", nb("<p>Každý jazyk má vlastní adresu, takže ho vyhledávač bere jako samostatnou stránku. V kódu je označené, která verze je pro koho, aby se Němcům neukazovala čeština.</p><p>Jazyk se dá přepnout na každé stránce a zůstanete na tom, co jste zrovna četli. Překládají se i věci, které na první pohled nevidíte: popisky obrázků, formuláře a texty pro Google.</p>"))
            + block("Weby, které jsem takhle dělal", nb("<h3>Extreme Line</h3><p>Práce ve výškách, web česky a anglicky. <a href=\"/reference/extreme-line\">Víc o webu</a></p><h3>Oblaca</h3><p>Obchodní firma s partnery v různých zemích. Web je česky, anglicky, německy a polsky a zboží si na něm mění sami. <a href=\"/reference/oblaca\">Víc o webu</a></p>"))
            + block("Na co si dát pozor", nb("<p>Často se přeloží jen úvodní stránka. Zahraniční zákazník pak jednou klikne a skončí v češtině. Radši udělejte tři stránky v angličtině pořádně než deset napůl.</p><p>A nestačí samotná vlaječka. Angličtinu čtou i lidé, kteří s Británií nemají nic společného, takže vedle ní patří i název jazyka.</p>"))
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Vícejazyčný web", desc, "Tvorba webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Vícejazyčný web pro firmy: čeština, angličtina, němčina | Tadeáš Ujváry", desc=desc,
                           h1="Vytvořím vám vícejazyčný web",
                           lede="Máte zákazníky v Německu, Polsku nebo ještě dál? Udělám vám web, kterému budou rozumět a který najdou i ve svém vyhledávači.",
                           crumbs=[("Vícejazyčný web", path)], body=body, schema=schema, nav="/tvorba-webu",
                           hero_img="work-extremeline.jpg")))

    # 8. tvorba webu Karlovy Vary
    path = "/tvorba-webu-karlovy-vary"
    faq = [
        ("Můžeme se potkat osobně?", "Jasně. Jsem z Karlových Varů, takže po Varech a okolí se rád sejdu. Když nemáte čas, vyřešíme to po telefonu."),
        ("Děláte i pro firmy ze Sokolova, Chebu nebo Ostrova?", "Ano, po celém kraji. V Sokolově jsem dělal web pro Mateřskou školu Vrchlického 80."),
        ("Pomůžete i s Googlem a Firmy.cz?", "Ano. Web do vyhledávačů přihlásím sám a s profilem na Googlu a zápisem na Firmy.cz vám poradím."),
        ("Kolik web stojí?", "Záleží na tom, jak velká je firma, co má web umět, jestli chcete administraci a jestli to spěchá. Zavolejte mi a řekneme si to. Návrh je zdarma a pevnou cenu znáte dopředu. Co s ní hýbe, je v článku <a href=\"/blog/co-ovlivnuje-cenu-webu\">Co ovlivňuje cenu webu</a>."),
    ]
    desc = "Tvorba webových stránek v Karlových Varech, Sokolově, Chebu, Ostrově a okolí. Weby pro firmy, řemeslníky a školy. Rád se s vámi sejdu."
    body = (block("Kdo weby dělá", nb("<p>Já sám. Jsem z Karlových Varů, web vám navrhnu, naprogramuju i spustím. Neposílám zakázku dál a nikdo další do ní nemluví.</p><p>S firmami z okolí se rád sejdu přímo u nich. Uvidím, jak pracujete, a podle toho se web dělá líp než podle e-mailu.</p>"))
            + block("Pro koho", nb("<ul><li><a href=\"/web-pro-remeslniky\">Řemeslníci a servisy</a>, kterým má web přivést telefonáty.</li><li><a href=\"/tvorba-webu\">Firmy a živnostníci</a>, kteří chtějí ukázat, co dělají.</li><li><a href=\"/web-pro-skoly-a-skolky\">Školy a školky</a>, které si chtějí obsah měnit samy.</li><li><a href=\"/redesign-webu\">Firmy se starým webem</a> na WordPressu nebo Webnode.</li></ul>"))
            + block("Kam jezdím", nb("<p>Karlovy Vary, <a href=\"/reference/ms-vrchlickeho\">Sokolov</a>, Cheb, Ostrov, Chodov, Nejdek, Mariánské Lázně, Františkovy Lázně, Aš a kamkoliv jinam v kraji. Zbytek republiky řeším na dálku.</p>"))
            + block("Aby vás našli i místní", nb("<p>Lidi nehledají „kvalitní služby“. Píšou „instalatér Sokolov“ nebo „kadeřnictví Karlovy Vary“. Na webu proto musí být napsané, co děláte a ve kterých městech.</p><p>Web přihlásím do Googlu a Seznamu. Když ještě nemáte firemní profil na Googlu nebo zápis na Firmy.cz, poradím vám s nimi. U místních firem to dělá hodně.</p>"))
            + block("Web ze Sokolova", nb("<p>Mateřská škola Sokolov, Vrchlického 80 přešla z Webnode na vlastní web. Rodiče na něm mají jídelníček, akce a zápis a školka si ho spravuje sama. <a href=\"/reference/ms-vrchlickeho\">Víc o webu školky</a></p>") + ref_cards(["ms-vrchlickeho", "extreme-line", "plynoservis-wilkes"]) + '<p style="margin-top:28px"><a class="ul" href="/reference/">Všechny reference</a></p>')
            + block("Časté otázky", faq_html(faq), ""))
    local_schema = service_schema(path, "Tvorba webových stránek Karlovy Vary", desc, "Tvorba webových stránek")
    local_schema["areaServed"] = [{"@type": "City", "name": c} for c in
                                  ["Karlovy Vary", "Sokolov", "Cheb", "Ostrov", "Chodov", "Nejdek", "Mariánské Lázně", "Františkovy Lázně", "Aš"]] \
        + [{"@type": "AdministrativeArea", "name": "Karlovarský kraj"}]
    schema = [local_schema, faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Tvorba webových stránek Karlovy Vary a okolí | Tadeáš Ujváry", desc=desc,
                           h1="Vytvořím vám webové stránky v Karlových Varech",
                           lede="Dělám weby pro firmy, řemeslníky a školy z Varů, Sokolova, Chebu a okolí. Jsem odsud, takže se klidně můžeme sejít.",
                           crumbs=[("Tvorba webových stránek Karlovy Vary", path)], body=body, schema=schema, nav="/tvorba-webu")))
    return [(p, doc, UPDATED[p]) for p, doc in out]

# ---------------------------------------------------------------- blog

ARTICLES = {
    "web-na-miru-nebo-wordpress": {
        "nav": "Web na míru, nebo WordPress?", "date": "2026-12-10", "updated": "2026-12-17",
        "title": "Web na míru, nebo WordPress? Co se hodí pro firmu",
        "desc": "Kdy se firmě vyplatí WordPress a kdy web na míru. Srovnání podle rychlosti, údržby, bezpečnosti a toho, kdo bude web upravovat.",
        "lede": "Weby na WordPressu nedělám, takže ode mě nečekejte úplně nestranný pohled. I tak jsou situace, kdy bych vám ho doporučil.",
        "body": [
            ("Kdy bych vzal WordPress", "<p>Když budete psát hodně článků a na webu bude pracovat víc lidí. Nebo když potřebujete něco, na co už existuje hotový plugin. Výhoda je i to, že WordPress umí spousta lidí, takže se snadno najde někdo, kdo web převezme.</p>"),
            ("Co na něm vadí", "<p>Musí se aktualizovat. Samotný WordPress, šablona i každý plugin zvlášť. Když to neděláte, web se dá snáz napadnout. Když to děláte, občas se po aktualizaci něco rozbije.</p><p>Šablony taky načítají spoustu kódu, který na vašem webu k ničemu není, a na mobilu je to poznat. A když chcete jen přepsat otevírací dobu, musíte se k ní v administraci nejdřív proklikat.</p>"),
            ("Co je jinak u webu na míru", "<p>Je v něm jen to, co potřebujete, takže se rychle načte. Nejsou tam pluginy, které by se musely hlídat. Vzhled se dělá pro vaši firmu a administrace jen na věci, které se mění, třeba aktuality nebo nabídku zboží.</p>"),
            ("Na co se předem zeptat", "<p>Větší změny na webu na míru udělá jen programátor. Zeptejte se proto dopředu, kde web poběží, kdo má přístup k doméně a co se stane, když budete chtít jít jinam. A doménu mějte vždycky napsanou na sebe.</p>"),
            ("Co si tedy vybrat", "<p>Potřebujete ukázat, co děláte, a chcete, aby se lidé ozvali? Na to stačí web na míru a nebudete se o něj muset moc starat. Chcete každý den vydávat články a psát je ve více lidech? Vezměte si WordPress.</p><p>Když si nejste jistí, zavolejte mi a řekněte, co má web dělat. Jak weby dělám já, je na stránce <a href=\"/tvorba-webu\">Tvorba webových stránek na míru</a>.</p>"),
        ],
    },
    "co-ma-mit-web-remeslnika": {
        "nav": "Co má mít web řemeslníka", "date": "2026-12-10", "updated": "2026-12-17",
        "title": "Co má mít web řemeslníka: 10 věcí, které přinášejí zakázky",
        "desc": "Deset věcí, které má mít web řemeslníka nebo servisu, aby lidé zavolali. Telefon, obor, města, fotky, recenze a profil na Googlu.",
        "lede": "Projděte si podle toho svůj web. Většinu věcí zvládnete opravit za odpoledne a programátora k tomu ani nepotřebujete.",
        "body": [
            ("1. Telefon úplně nahoře", "<p>Dejte číslo do hlavičky a udělejte z něj odkaz, aby na mobilu stačilo klepnout. Kdo ho musí hledat až dole na stránce, zavolá jinam.</p>"),
            ("2. Co děláte, hned v první větě", "<p>„Servis a opravy plynových kotlů“ řekne víc než „Vítejte na našich stránkách“.</p>"),
            ("3. Kam jezdíte", "<p>Vypište města a okresy. Lidé se nebudou muset ptát a Google bude vědět, komu vás má ukázat.</p>"),
            ("4. Vlastní fotky", "<p>Vyfoťte pár hotových zakázek telefonem. Chlapíka v čisté helmě z fotobanky už lidé viděli na deseti jiných webech.</p>"),
            ("5. Seznam prací", "<p>Stačí v bodech. Pište je tak, jak o nich mluví zákazníci: „výměna bojleru“, „ucpaný odpad“.</p>"),
            ("6. Autorizace a certifikáty", "<p>Když jste autorizovaný servis nějaké značky, napište to nahoru. Ale jen když to platí. Zákazník si to může ověřit u výrobce.</p>"),
            ("7. Recenze", "<p>Dvě tři věty od skutečného zákazníka, nejlíp se jménem. Pokud máte recenze na Googlu, dejte na ně odkaz.</p>"),
            ("8. Ať se web rychle načte", "<p>Lidé vás často hledají z mobilu a někdy se slabým signálem. Nejvíc zdržují velké fotky, takže je před nahráním zmenšete.</p>"),
            ("9. Krátký formulář", "<p>Jméno, telefon a co se děje. Víc se zeptáte, až zavoláte zpátky.</p>"),
            ("10. Profil na Googlu a Firmy.cz", "<p>Hodně lidí na web vůbec nedojde a vybere si firmu rovnou z mapy. Založte si profil na Googlu i zápis na Firmy.cz, vyplňte je celé a přidejte fotky. Obojí je zdarma.</p>"),
            ("Ukázka", "<p>Podle tohohle seznamu jsem dělal web pro <a href=\"/reference/plynoservis-wilkes\">Plynoservis Wilkes</a>. Další weby jsou na stránce <a href=\"/web-pro-remeslniky\">Web pro řemeslníky</a>.</p>"),
        ],
    },
    "co-ovlivnuje-cenu-webu": {
        "nav": "Co ovlivňuje cenu webu", "date": "2026-12-10", "updated": "2026-12-17",
        "title": "Co ovlivňuje cenu webu na míru",
        "desc": "Proč jeden web stojí víc než druhý: počet stránek, texty, administrace, jazyky a napojení na další programy. A co napsat, abyste dostali přesnou cenu.",
        "lede": "Na webu ceník nemám, protože dva stejné weby jsem ještě nedělal. Můžu vám ale říct, za co se platí.",
        "body": [
            ("Kolik je na webu práce", "<p>Nejde ani tak o počet stránek jako o to, jak moc se od sebe liší. Deset referencí, které vypadají stejně, je rychlejších než pět stránek, z nichž je každá jiná.</p>"),
            ("Texty a fotky", "<p>Když je máte hotové, ušetříte. Když je musím napsat, přebrat ze starého webu nebo upravit, je to práce navíc. Nešetřil bych na nich ale, protože kvůli nim lidé na web chodí.</p>"),
            ("Administrace", "<p>Vyplatí se, když se na webu pořád něco mění, třeba jídelníček nebo nabídka zboží. Zaplatíte ji jednou a pak si všechno měníte sami. Pokud otevírací dobu změníte jednou za rok, nepotřebujete ji.</p>"),
            ("Jazyky", "<p>Každý další jazyk se musí přeložit, zkontrolovat a vložit. Ve čtyřech jazycích je to čtyřikrát.</p>"),
            ("Napojení na další programy", "<p>Rezervace, platby, CRM nebo rozesílání e-mailů. Každá z těch věcí se programuje a zkouší zvlášť.</p>"),
            ("Provoz", "<p>Každý rok zaplatíte doménu a někdy i hosting. Jednoduchý web bez WordPressu a placených pluginů vyjde na provoz většinou výrazně levněji.</p>"),
            ("Tři weby pro představu", "<p>Nejmenší je web jako <a href=\"/reference/plynoservis-wilkes\">Plynoservis Wilkes</a>. Všechno je na jedné stránce a hlavní je telefon.</p><p>Větší je <a href=\"/reference/ms-vrchlickeho\">MŠ Vrchlického</a>. Má 11 stránek a administraci, ve které si školka mění jídelníček, akce a dokumenty.</p><p>Nejrozsáhlejší z nich je <a href=\"/reference/oblaca\">Oblaca</a>. Je ve čtyřech jazycích a má vlastní správu zboží.</p>"),
            ("Jak se platí", "<p>Cenu víte dopředu z nabídky. Na začátku můžu chtít zálohu, zpravidla nejvýš polovinu, a zbytek platíte po předání webu. Faktury mají zpravidla splatnost 14 dní. V ceně jsou zpravidla dvě kola připomínek. Když se zadání hodně změní, počítá se to jako vícepráce. Přesně je to popsané v <a href=\"/obchodni-podminky\">obchodních podmínkách</a>.</p>"),
            ("Co mi napsat", "<p>Co firma dělá, co má na webu být, jestli máte texty a fotky a jestli si chcete obsah měnit sami. Stačí pár vět. Nebo zavolejte a projdeme to spolu. Pošlu vám pevnou cenu a seznam toho, co v ní je.</p><p>Jak web vzniká, je na stránce <a href=\"/tvorba-webu\">Tvorba webových stránek na míru</a>.</p>"),
        ],
        "faq": [
            ("Proč nemáte ceník?", "Protože každý web je jinak velký. Napište mi pár vět o firmě a pošlu vám pevnou cenu. K ničemu vás to nezavazuje."),
            ("Jak se platí?", "Převodem na fakturu, splatnost je zpravidla 14 dní. Na začátku můžu chtít zálohu, zpravidla nejvýš polovinu. Zbytek platíte po předání webu."),
            ("Připočítáváte DPH?", "Ne, nejsem plátce DPH."),
            ("Kolik připomínek je v ceně?", "Zpravidla dvě kola. Když se zadání hodně změní, počítá se to jako vícepráce."),
            ("Co když budu chtít něco navíc?", "Domluvíme se. Může se tím ale změnit cena i termín."),
        ],
    },
    "jak-dostat-web-do-googlu-a-seznamu": {
        "nav": "Jak dostat web do Googlu a na Seznam", "date": "2026-12-12", "updated": "2026-12-17",
        "title": "Jak dostat nový web do Googlu a na Seznam",
        "desc": "Nový web se ve vyhledávání neukáže sám. Co nastavit v Google Search Console a Seznam Webmaster, k čemu je sitemap a jak dlouho to trvá.",
        "lede": "Spustili jste web, zadáte jeho název do Googlu a nic. Není rozbitý. Google o něm jen ještě neví a dá se mu to říct.",
        "body": [
            ("Proč tam není", "<p>Vyhledávač chodí po internetu přes odkazy. Na nový web žádný nevede, takže na něj nemá jak přijít. Můžete čekat, až na něj časem narazí, nebo mu o něm řeknete sami. Zabere to zhruba půl hodiny.</p>"),
            ("1. Google Search Console", "<p>Je to nástroj od Googlu a je zdarma. Přidáte do něj svůj web a potvrdíte, že je váš. Buď záznamem u firmy, kde máte doménu, nebo souborem nahraným na web.</p><p>Pak tam pošlete mapu webu (sitemap) a u hlavních stránek kliknete na požádat o indexování. Google je obvykle projde během několika dní.</p>"),
            ("2. Seznam Webmaster", "<p>Seznam pořád používá dost lidí, hlavně starších. Má vlastní nástroj, který se jmenuje Seznam Webmaster, a postup je stejný: přidat web, ověřit ho a poslat mapu.</p>"),
            ("3. Sitemap a robots.txt", "<p>Sitemap je seznam všech stránek na webu. V souboru robots.txt zase stojí, kam vyhledávač smí a kde ten seznam najde.</p><p>Pozor na jednu věc. Když se web staví, často se vyhledávačům zakáže, aby ho ukazovaly. Po spuštění se na to pak zapomene. Jestli se váš web v Googlu ani po týdnech neobjevil, zkontrolujte nejdřív tohle.</p>"),
            ("4. IndexNow", "<p>Tímhle pošlete vyhledávači zprávu, že na webu přibyla nebo se změnila stránka. Funguje pro Seznam a Bing, Google to nepoužívá. Hodí se, když na web často něco přidáváte.</p>"),
            ("5. Profil na Googlu a Firmy.cz", "<p>Pokud máte zákazníky z okolí, hodně z nich si vás najde na mapě. Založte si firemní profil na Googlu a zápis na Firmy.cz, vyplňte je a dejte do nich odkaz na web. Obojí je zdarma.</p>"),
            ("6. Odkazy z jiných webů", "<p>Začněte tím, co máte po ruce. Dejte web na svůj Facebook, do oborového katalogu, požádejte dodavatele nebo obec, jestli na vás neodkážou ze seznamu firem.</p>"),
            ("Jak dlouho to trvá", "<p>Na Googlu se první stránky obvykle ukážou během několika dní, na Seznamu to bývá o něco déle. Dostat se nahoru na slovo „instalatér“ ale trvá měsíce. Mnohem dřív se chytnete na něco konkrétního, třeba „servis plynových kotlů Poděbrady“. Proto na web napište, co přesně děláte a kde.</p>"),
            ("U webů ode mě", "<p>Tohle všechno udělám při spuštění za vás a pak zkontroluju, že se stránky ve vyhledávání opravdu ukázaly. Víc je na stránce <a href=\"/tvorba-webu\">Tvorba webových stránek na míru</a>.</p>"),
        ],
    },
    "stavebnice-nebo-web-na-miru": {
        "nav": "Webnode, Wix, nebo web na míru?", "date": "2026-12-12", "updated": "2026-12-17",
        "title": "Webnode, Wix, nebo web na míru? Kdy stačí stavebnice",
        "desc": "Kdy firmě stačí Webnode nebo Wix a kdy už je lepší web na míru. Co stavebnice stojí, co neumí a jak z ní přejít jinam.",
        "lede": "Web na Webnode nebo Wixu zvládnete za odpoledne sami. Někomu to bude stačit roky, jiný na tom po čase narazí.",
        "body": [
            ("Komu stačí", "<p>Když začínáte, nemáte peníze nazbyt a potřebujete na internet dát telefon a otevírací dobu. Je to rychlé, levné a moc se toho nedá pokazit. Na první rok bych se toho nebál.</p>"),
            ("Kde to začne vadit", "<p>Vlastní doména a web bez reklam bývají až v placeném tarifu a ten platíte pořád. Za pár let vás to může vyjít podobně jako web na míru.</p><p>Vzhled si vybíráte z hotových šablon a moc s nimi nepohnete. Web bývá na mobilu pomalejší, protože se načítají i funkce, které nepoužíváte.</p><p>A hlavně si ho obvykle nemůžete odnést. Když chcete od stavebnice odejít, děláte web znovu.</p>"),
            ("Co je jinak u webu na míru", "<p>Zaplatíte víc na začátku, provoz pak bývá levný. Web se dělá podle toho, co u vás lidé hledají, a kód i doména jsou vaše, takže ho může převzít kdokoliv jiný.</p><p>Nevýhoda je, že na větší změny potřebujete programátora.</p>"),
            ("Příklad ze Sokolova", "<p>Mateřská škola Sokolov, Vrchlického 80 měla web na Webnode. Všechno na něm bylo, jen se to špatně hledalo. Na novém mají rodiče jídelníček, akce a zápis hned na úvodu a školka si obsah mění sama. <a href=\"/reference/ms-vrchlickeho\">Víc o webu školky</a></p>"),
            ("Kdy je čas na změnu", "<ul><li>Web se na mobilu dlouho načítá.</li><li>Chcete něco upravit a stavebnice to neumí.</li><li>Lidé volají a ptají se na věci, které mají být na webu.</li><li>Nechcete web posílat větším zákazníkům.</li></ul>"),
            ("Jak přejít jinam", "<p>Texty, fotky i dokumenty se dají přenést a doména zůstane stejná. Staré adresy se přesměrují, aby fungovaly odkazy. Do té doby normálně běží starý web. Jak to dělám já, je na stránce <a href=\"/redesign-webu\">Redesign webu</a>.</p>"),
        ],
    },
    "co-pripravit-pred-tvorbou-webu": {
        "nav": "Co si připravit před tvorbou webu", "date": "2026-12-12", "updated": "2026-12-17",
        "title": "Co si připravit, než si objednáte web",
        "desc": "Co mít po ruce, než si necháte udělat web: k čemu má být, texty, fotky, logo a přístup k doméně. A co dělat, když nic z toho nemáte.",
        "lede": "Nic z toho není povinné. Čím víc toho ale budete mít, tím rychleji bude web hotový a tím míň za něj zaplatíte.",
        "body": [
            ("1. K čemu web má být", "<p>Zkuste to říct jednou větou. Třeba „chci, aby mi lidé z okolí volali kvůli opravě kotle“. Podle toho se pozná, co má být na webu první.</p>"),
            ("2. Kdo u vás nakupuje", "<p>Napište, kdo vám volá, odkud je a na co se ptá. Otázky, které slyšíte každý týden, patří na web i s odpovědí.</p>"),
            ("3. Texty", "<p>Stačí body: co děláte, pro koho a kde. Pravopis neřešte, to upravím. Když chcete zveřejnit ceny, přidejte i ty.</p>"),
            ("4. Fotky", "<p>Vaše práce, dílna, lidé, auto s logem. Z telefonu to stačí, jen ať jsou ostré.</p>"),
            ("5. Logo", "<p>Pošlete ho v co nejlepší kvalitě, nejlíp jako SVG, PDF nebo AI. Grafik nebo tiskárna, která vám ho dělala, ho obvykle má. Když logo nemáte, web se bez něj obejde.</p>"),
            ("6. Doména a hesla", "<p>Zjistěte, kde máte doménu zaregistrovanou a na koho je napsaná. Když už nějaký web máte, budeme potřebovat přístup i k němu. Proč je to důležité, píšu v článku <a href=\"/blog/domena-a-hosting\">Doména a hosting: co si pohlídat</a>.</p>"),
            ("7. Weby, které se vám líbí", "<p>Pošlete dva nebo tři odkazy a ke každému napište, co se vám na něm líbí. Nemusí být z vašeho oboru.</p>"),
            ("8. Kdo bude web upravovat", "<p>Jestli se na něm bude pořád něco měnit, vyplatí se administrace. Jestli jednou za rok, stačí mi napsat a změním to.</p>"),
            ("Když nemáte nic", "<p>Zavolejte mi. Projdeme to po telefonu a zbytek doplníme časem. Co hýbe s cenou, je v článku <a href=\"/blog/co-ovlivnuje-cenu-webu\">Co ovlivňuje cenu webu</a>.</p>"),
        ],
    },
    "domena-a-hosting": {
        "nav": "Doména a hosting: co si pohlídat", "date": "2026-12-12", "updated": "2026-12-17",
        "title": "Doména a hosting: co si pohlídat, aby web patřil vám",
        "desc": "Na koho má být napsaná doména, jaké přístupy chtít od toho, kdo vám dělá web, a jak při stěhování nepřijít o e-maily.",
        "lede": "Doménu vám před lety zařídil známý a dnes nevíte, na koho je napsaná? Zjistěte to radši dřív, než ji budete potřebovat.",
        "body": [
            ("Jaký je v tom rozdíl", "<p>Doména je adresa, třeba vasefirma.cz, a platí se každý rok. Hosting je místo, kde web leží. Hosting se dá změnit snadno. Když přijdete o doménu, přijdete o adresu, kterou máte na autě, na vizitkách a na fakturách.</p>"),
            ("Doména má být napsaná na vás", "<p>Domény .cz eviduje CZ.NIC a u každé je napsaný držitel. Máte to být vy nebo vaše firma. Žádná agentura ani kamarád, co vám kdysi dělal web. Podívat se můžete na nic.cz.</p><p>Pokud je tam někdo jiný, požádejte ho o převod, dokud spolu vycházíte.</p>"),
            ("Co všechno máte mít u sebe", "<ul><li>Přihlášení k firmě, kde je doména zaregistrovaná.</li><li>Přístup k nastavení DNS, které určuje, kam doména vede.</li><li>Přístup k hostingu.</li><li>Soubory webu, pokud jste si je zaplatili.</li><li>Hesla k e-mailům na doméně.</li></ul><p>Uložte si to na jedno bezpečné místo. Až budete chtít web předat někomu jinému, budete za to rádi.</p>"),
            ("Pozor na e-maily", "<p>Adresy jako info@vasefirma.cz jsou navázané na doménu a někdy i na hosting. Než se bude web stěhovat, zeptejte se, co bude s poštou. Když se to udělá dobře, vůbec to nepoznáte.</p>"),
            ("Platí se každý rok", "<p>Když doménu zapomenete zaplatit, přestane fungovat web i e-maily. Po čase si ji může koupit někdo jiný. Zapněte si automatické prodlužování a zkontrolujte, že upozornění chodí na e-mail, který čtete.</p>"),
            ("Na co se zeptat, než web objednáte", "<ul><li>Na koho bude doména napsaná?</li><li>Kde web poběží a kolik to bude stát ročně?</li><li>Dostanu přístupy a soubory webu?</li><li>Co když budu chtít odejít k někomu jinému?</li></ul>"),
            ("U mě", "<p>Web spouštím na vaší doméně a ta zůstává vaše. Firmě ATP HEAT jsem stěhoval web na nový hosting a pohlídal jsem, aby dál fungovaly e-maily i poptávkový formulář. Víc je na stránce <a href=\"/redesign-webu\">Redesign webu</a>.</p>"),
        ],
    },
    "rychlost-webu": {
        "nav": "Rychlost webu: jak ji změřit", "date": "2026-12-12", "updated": "2026-12-17",
        "title": "Rychlost webu: proč na ní záleží a jak ji změřit",
        "desc": "Jak si zdarma změřit rychlost webu v PageSpeed Insights, co znamenají zkratky LCP, INP a CLS a co weby nejčastěji zpomaluje.",
        "lede": "Vypněte si na mobilu wi-fi a otevřete svůj web. Jestli vás to čekání štve, vaše zákazníky taky.",
        "body": [
            ("Proč to řešit", "<p>Když se web dlouho načítá, část lidí to vzdá a zkusí další výsledek. Google navíc rychlost bere jako jednu z věcí, podle kterých weby řadí.</p>"),
            ("Jak ji změřit", "<p>Otevřete pagespeed.web.dev, vložte adresu svého webu a počkejte na výsledek. Je to nástroj od Googlu a je zdarma. Dívejte se hlavně na čísla pro mobil.</p><p>Nad 90 bodů je to výborné. Mezi 50 a 89 je co zlepšovat. Pod 50 je web pomalý.</p>"),
            ("Co znamenají ty zkratky", "<ul><li><strong>LCP</strong> je doba, než se ukáže to největší na stránce, většinou hlavní fotka nebo nadpis. Dobré je do 2,5 vteřiny.</li><li><strong>INP</strong> říká, jak rychle web zareaguje, když na něco klepnete. Dobré je do 200 milisekund.</li><li><strong>CLS</strong> měří, jak moc stránka při načítání skáče. Znáte to, chcete na něco klepnout a ono to uhne. Dobré je do 0,1.</li></ul>"),
            ("Co weby zpomaluje", "<p>Nejčastěji fotky. Z foťáku nebo telefonu mají několik megabajtů a někdo je na web nahraje tak, jak jsou.</p><p>Potom pluginy, chatovací okna, sledovací kódy a vložené mapy. Každá z těch věcí něco stahuje, i když ji nikdo nepoužije. A někdy je prostě pomalý hosting.</p>"),
            ("Co s tím", "<p>Začněte fotkami, zmenšete je a uložte třeba jako WebP. Pak vyhoďte pluginy a skripty, které nepoužíváte. Mapu nebo video nechte načíst, až když k nim člověk dojde.</p><p>U starého webu s těžkou šablonou to ale pomůže jen trochu a vyplatí se spíš udělat ho znovu.</p>"),
            ("U mých webů", "<p>Píšu je ručně, takže v nich nic navíc není. Fotky zmenšuju a písma ukládám přímo na web. Proč nepoužívám WordPress, jsem napsal v článku <a href=\"/blog/web-na-miru-nebo-wordpress\">Web na míru, nebo WordPress?</a></p>"),
        ],
    },
}


def cz_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)}. {int(m)}. {y}"


ABOUT_AUTHOR = ("<p>Jsem Tadeáš Ujváry z Karlových Varů a dělám weby pro firmy z celé republiky. "
                "<a href=\"/o-mne\">Víc o mně</a></p>")


def build_article(slug, a):
    path = f"/blog/{slug}"
    updated = a.get("updated", a["date"])
    body = "".join(block(h, nb(b)) for h, b in a["body"])
    schema = [{
        "@type": "BlogPosting", "@id": f"{SITE}{path}#article", "headline": a["title"], "description": a["desc"],
        "url": SITE + path, "mainEntityOfPage": {"@id": f"{SITE}{path}#webpage"}, "inLanguage": "cs-CZ",
        "datePublished": a["date"], "dateModified": updated, "image": f"{SITE}/og.png",
        "author": {"@id": f"{SITE}/#person"}, "publisher": {"@id": f"{SITE}/#person"},
    }]
    if a.get("faq"):
        body += block("Časté otázky", faq_html(a["faq"]), "")
        schema.append(faq_schema(a["faq"], SITE + path))
    body += block("O autorovi", nb(ABOUT_AUTHOR))
    keys = list(ARTICLES)
    i = keys.index(slug)
    # rotate so every article gets linked from somewhere
    others = [(f"/blog/{s}", ARTICLES[s]["nav"], ARTICLES[s]["lede"]) for s in (keys[i + 1:] + keys[:i])[:4]]
    body += block("Další články", link_list(others), "")
    meta = f'<a class="ul" href="/o-mne">Tadeáš Ujváry</a> · {cz_date(a["date"])}'
    return path, page(path=path, title=f"{a['title']} | Tadeáš Ujváry", desc=a["desc"], h1=a["title"],
                      lede=a["lede"], crumbs=[("Blog", "/blog/"), (a["nav"], path)], body=body, schema=schema,
                      nav="/blog/", meta=meta, og_type="article", published=a["date"], modified=updated), updated


def build_blog_index():
    path = "/blog/"
    newest = sorted(ARTICLES.items(), key=lambda kv: kv[1]["date"], reverse=True)
    items = [(f"/blog/{s}", a["title"], a["lede"]) for s, a in newest]
    schema = [{"@type": "Blog", "@id": f"{SITE}{path}#blog", "name": "Blog Tadeáše Ujváryho", "inLanguage": "cs-CZ",
               "author": {"@id": f"{SITE}/#person"},
               "blogPost": [{"@id": f"{SITE}/blog/{s}#article"} for s in ARTICLES]}]
    return path, page(path=path, title="Blog o webech pro firmy | Tadeáš Ujváry",
                      desc="Co stojí web, kdy stačí Webnode, na koho napsat doménu a jak dostat web do Googlu a na Seznam. Články pro firmy a řemeslníky.",
                      h1="Blog o webech pro firmy", lede="Odpovědi na věci, které se vyplatí vědět, než si necháte udělat web.",
                      crumbs=[("Blog", path)], body=block("Články", link_list(items), ""), schema=schema,
                      nav="/blog/"), UPDATED[path]

# ---------------------------------------------------------------- about

def build_about():
    path = "/o-mne"
    links = [f'<a href="/reference/{s}">{r["name"]}</a>' for s, r in REFS.items()]
    refs = ", ".join(links[:-1]) + " a " + links[-1]

    def facts(rows):
        return '<dl class="facts">' + "".join(f"<div><dt>{nb(k)}</dt><dd>{v}</dd></div>" for k, v in rows) + "</dl>"

    portrait = ('<picture class="portrait">'
                '<source srcset="/assets/portrait-dark-744.webp 744w, /assets/portrait-dark.webp 1464w" '
                'sizes="(max-width: 860px) 260px, 420px" media="(prefers-color-scheme: dark)" width="1464" height="1500">'
                '<img src="/assets/portrait.webp" srcset="/assets/portrait-744.webp 744w, /assets/portrait.webp 1464w" '
                'sizes="(max-width: 860px) 260px, 420px" width="1464" height="1500" fetchpriority="high" '
                'alt="Tadeáš Ujváry z profilu, černobílý portrét"></picture>')
    body = (block("Co dělám", nb("<p>Hlavně weby pro firmy, <a href=\"/web-pro-remeslniky\">řemeslníky</a> a <a href=\"/web-pro-skoly-a-skolky\">školy</a>. Buď úplně nové, nebo <a href=\"/redesign-webu\">místo starých</a>, a když je potřeba, tak i <a href=\"/vicejazycny-web\">ve více jazycích</a>.</p><p>Vedle toho programuju <a href=\"/aplikace-na-miru\">aplikace</a>, <a href=\"/automatizace\">automatizace přes n8n a AI</a> a dělám <a href=\"/produktove-fotky-a-videa\">produktové fotky a videa</a> pro e-shopy.</p>"))
            + block("Jak jsem začal", nb("<p>Moje první zakázka nebyl web, ale aplikace. Stavební deník pro klienta, který se mi ozval na příspěvek na Facebooku. Od té doby jsem dělal pro řemeslníky, obchodní firmy, e-shopy i školku.</p><p>Ve volném čase programuju vlastní aplikace, zkouším, co všechno jde udělat s umělou inteligencí, a učím se nové věci.</p>"))
            + block("Jak pracuju", nb("<p>Sám. Kdo s vámi mluví, ten vám web i udělá.</p><p>Nejdřív vám zdarma ukážu návrh. Když se vám líbí, zaplatíte polovinu, a zbytek až po spuštění. Na zprávy a maily odpovídám do 24 hodin.</p><p>WordPress ani hotové šablony nepoužívám. A na web nepíšu věci, které nejsou pravda, třeba vymyšlené roky praxe.</p><p>Většinu zakázek vyřeším po telefonu a e-mailem. S firmami z Varů a okolí se rád sejdu.</p>"))
            + block("Pro koho jsem pracoval", nb(f"<ul><li><strong>Weby:</strong> {refs}.</li><li><strong>Stěhování webu na nový hosting:</strong> ATP HEAT.</li><li><strong>Produktové fotky a videa:</strong> Dr. Jungle, Auto Stojčín, FRUWE, Jsemfit.cz a Vitestin (NATURA IMUNECO).</li><li><strong>Další klienti:</strong> Ordinace-čekárny.cz, Autodílos a PH Professional.</li></ul><p>Víc o jednotlivých webech je v <a href=\"/reference/\">referencích</a>.</p>"))
            + block("S&nbsp;čím pracuju", facts([
                ("Weby a aplikace", "React, Next.js, TypeScript, Tailwind CSS"),
                ("Jednodušší weby", "HTML, CSS a JavaScript bez frameworku"),
                ("Data", "Supabase, Firebase"),
                ("Provoz", "Cloudflare, Vercel"),
                ("Automatizace", "n8n, AI"),
                ("Návrh", "Figma"),
                ("Jazyky", "Čeština, angličtina")]), "")
            + block("Kde mě najdete", facts([
                ("GitHub", f'<a class="ul" href="{GITHUB}" target="_blank" rel="me noopener">github.com/TadeasUjvary ↗</a>'),
                ("LinkedIn", f'<a class="ul" href="{LINKEDIN}" target="_blank" rel="me noopener">linkedin.com/in/tadeas-ujvary ↗</a>'),
                ("dev.to", f'<a class="ul" href="{DEVTO}" target="_blank" rel="me noopener">dev.to/tadeasujvary ↗</a>'),
                ("Firmy.cz", f'<a class="ul" href="{FIRMY}" target="_blank" rel="noopener">Tadeáš Ujváry, Karlovy Vary ↗</a>'),
                ("E-mail", f'<a class="ul" href="mailto:{EMAIL}">{EMAIL}</a>'),
                ("Telefon", f'<a class="ul" href="tel:{PHONE}">{PHONE_TXT}</a>')]), "")
            + block("Fakturační údaje", facts([
                ("Jméno", "Tadeáš Ujváry"),
                ("IČO", "23468165"),
                ("Sídlo", "Dubová 470/5, Bohatice, 360&nbsp;04 Karlovy Vary"),
                ("Forma", "Fyzická osoba podnikající dle živnostenského zákona"),
                ("DPH", "Neplátce DPH"),
                ("Podmínky", '<a class="ul" href="/obchodni-podminky">Obchodní podmínky</a>')]), ""))
    person = {**PERSON,
              "description": "Tadeáš Ujváry je vývojář a designér z Karlových Varů. Dělá weby na míru, webové aplikace "
                             "a automatizace přes n8n a AI pro firmy z celé ČR.",
              "knowsAbout": ["Tvorba webů na míru", "Webdesign", "Frontend vývoj", "Next.js", "React", "TypeScript",
                             "Tailwind CSS", "Supabase", "Firebase", "Cloudflare", "Vercel", "Figma", "UI/UX Design",
                             "Automatizace", "n8n", "AI"]}
    return path, page(path=path, title="Tadeáš Ujváry: vývojář a designér webů z Karlových Varů", h1="O mně",
                      desc="Tadeáš Ujváry z Karlových Varů. Dělám weby pro firmy, řemeslníky a školy. Jak pracuju, "
                           "pro koho jsem dělal, kontakt a fakturační údaje.",
                      lede="Jmenuju se Tadeáš Ujváry, jsem z Karlových Varů a studuju informační technologie. Weby, aplikace a automatizace dělám vedle školy pro firmy z celé republiky.",
                      crumbs=[("O mně", path)], body=body, schema=[], page_type="ProfilePage",
                      main_entity=f"{SITE}/#person", person=person, aside=portrait), UPDATED[path]

# ---------------------------------------------------------------- main

def main():
    pages = build_services() + [build_about()]
    pages += [build_reference(s, r) for s, r in REFS.items()] + [build_reference_index()]
    pages += [build_article(s, a) for s, a in ARTICLES.items()] + [build_blog_index()]
    for path, doc, _ in pages:
        f = ROOT / path.lstrip("/") / "index.html" if path.endswith("/") else ROOT / (path.lstrip("/") + ".html")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(doc, encoding="utf-8")
        print("wrote", f.relative_to(ROOT))
    # sitemap: home + legal + generated pages
    urls = [("/", "1.0", "monthly", HOME_LASTMOD), ("/obchodni-podminky", "0.3", "yearly", TERMS_LASTMOD)]
    urls += [(p, "0.9" if p in [s[0] for s in SERVICES] else "0.7", "monthly", d) for p, _, d in pages]
    rows = "\n".join(f"  <url>\n    <loc>{SITE}{p}</loc>\n    <lastmod>{d}</lastmod>\n"
                     f"    <changefreq>{c}</changefreq>\n    <priority>{pr}</priority>\n  </url>" for p, pr, c, d in urls)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n',
        encoding="utf-8")
    print("wrote sitemap.xml with", len(urls), "urls")


if __name__ == "__main__":
    main()
