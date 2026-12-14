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
GITHUB = "https://github.com/TadeasUjvary"
FIRMY = "https://www.firmy.cz/detail/14112439-tadeas-ujvary-karlovy-vary-bohatice.html"
LINKEDIN = "https://www.linkedin.com/in/tadeas-ujvary"
DEVTO = "https://dev.to/tadeasujvary"
BEACON = 'ae2425b2f2ba46db842d1a4968dc9fb4'

# Sitemap lastmod for the hand-written pages. Generated pages carry their own date (UPDATED,
# REFS/ARTICLES "updated"): bump a date only when that page's content or JSON-LD really changes.
HOME_LASTMOD = "2026-12-14"
TERMS_LASTMOD = "2026-11-25"

# Entity nodes repeated on every generated page, because Google does not follow an @id to
# another URL. Keep the values in sync with the JSON-LD in index.html.
WEBSITE = {
    "@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": "Tadeáš Ujváry",
    "alternateName": ["Tadeas Ujvary"],
    "description": "Weby na míru psané od nuly, UI/UX návrh a automatizace přes n8n a AI.",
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
    "description": "Tvorba webů na míru, UI/UX design a automatizace přes n8n a AI.",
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
OG_ALT = {"og.png": "Tadeáš Ujváry, web developer a designér, weby na míru",
          "work-aivideo.jpg": "Před a po: obyčejná fotka hodinek z e-shopu a z ní vytvořený produktový vizuál"}

# Shared page styles, inlined into every generated page (one request less)
PAGE_CSS = (ROOT / "assets" / "page.css").read_text(encoding="utf-8").strip()

ARROW = ('<svg class="arrow" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" '
         'aria-hidden="true"><path d="M4.5 11.5l7-7M5.5 4.5h6v6"/></svg>')

# ---------------------------------------------------------------- shared data

SERVICES = [
    ("/tvorba-webu", "Tvorba webových stránek", "Firemní webové stránky psané od nuly, bez šablon a bez WordPressu."),
    ("/web-pro-remeslniky", "Web pro řemeslníky", "Weby pro servisy a řemeslné firmy, které mají přinášet telefonáty."),
    ("/redesign-webu", "Redesign webu", "Nový web místo starého WordPressu nebo stavebnice."),
    ("/automatizace", "Automatizace a AI", "E-maily, tabulky, CRM a AI propojené přes n8n."),
    ("/aplikace-na-miru", "Aplikace na míru", "Zakázky, nabídky, faktury a připomínky v mobilu pro řemeslníky a malé firmy."),
    ("/produktove-fotky-a-videa", "Produktové fotky a videa", "Vizuály a videa pro e-shopy a sítě bez fotostudia."),
    ("/web-pro-skoly-a-skolky", "Web pro školy a školky", "Přehledný web, na kterém si škola sama spravuje jídelníček, akce a dokumenty."),
    ("/vicejazycny-web", "Vícejazyčný web", "Weby ve dvou a více jazycích pro firmy se zahraničními zákazníky."),
    ("/tvorba-webu-karlovy-vary", "Tvorba webových stránek Karlovy Vary", "Weby pro firmy z Karlových Varů a okolí, s možností osobní schůzky."),
]

# Last real change of each service, index and about page (sitemap lastmod).
# Seeded from git log (2026-12-13); all bumped on 2026-12-14 for the shared JSON-LD entities.
UPDATED = {
    "/tvorba-webu": "2026-12-14",
    "/web-pro-remeslniky": "2026-12-14",
    "/redesign-webu": "2026-12-14",
    "/automatizace": "2026-12-14",
    "/aplikace-na-miru": "2026-12-14",
    "/produktove-fotky-a-videa": "2026-12-14",
    "/web-pro-skoly-a-skolky": "2026-12-14",
    "/vicejazycny-web": "2026-12-14",
    "/tvorba-webu-karlovy-vary": "2026-12-14",
    "/reference/": "2026-12-14",
    "/blog/": "2026-12-14",
    "/o-mne": "2026-12-14",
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
      {navlink("/tvorba-webu", "Služby")}
      {navlink("/reference/", "Reference", True)}
      {navlink("/blog/", "Blog", True)}
      <a href="#kontakt">Kontakt</a>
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
      <p class="big">Pošlete pár vět o&nbsp;projektu. Ozvu se s&nbsp;návrhem řešení a&nbsp;cenovou nabídkou, nezávazně.</p>
      <a class="mail ul" href="mailto:{EMAIL}">{EMAIL}</a>
      <p class="alt"><a class="ul" href="tel:{PHONE}">{PHONE_TXT}</a> &nbsp;·&nbsp; Karlovy Vary, pro firmy z&nbsp;celé ČR</p>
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
        "short": "Katalog pouťových atrakcí pro firmu, která jezdí po celé ČR",
        "title": "Kolotoče Janeček: web s katalogem pouťových atrakcí",
        "desc": "Reference: web pro Kolotoče Janeček, pouťové atrakce po celé ČR. Katalog atrakcí, fotogalerie, časté dotazy a poptávka na jednom místě.",
        "lede": "Kolotoče Janeček jezdí s atrakcemi na poutě, městské slavnosti a festivaly po celé republice. Potřebovali web, kde pořadatel rychle uvidí, co mu můžou přivézt.",
        "facts": [("Klient", "Kolotoče Janeček"), ("Obor", "Pouťové atrakce, pronájem atrakcí na akce"),
                  ("Co jsem dělal", "Návrh, kód, spuštění"), ("Technologie", "HTML, CSS, JavaScript, bez frameworku")],
        "task": "<p>Pořadatel pouti nebo firemní akce potřebuje vědět tři věci: jaké atrakce firma má, jak vypadají naživo a jak ji poptat. Dřív to firma vysvětlovala po telefonu a posílala fotky jednotlivě.</p>",
        "solution": "<ul><li>Úvodní stránka s nabídkou atrakcí rozdělenou na rodinné kolotoče, adrenalinové atrakce a doplňky jako skákací hrady nebo cukrová vata.</li><li>Přehled akcí, na které firma jezdí: poutě, městské slavnosti, festivaly, firemní akce a dětské dny.</li><li>Fotogalerie z reálných akcí se zvětšením fotek, na samostatné stránce i jako náhled na úvodu.</li><li>Časté dotazy k pronájmu a organizaci a kontakt s tlačítkem pro poptávku a zavolání.</li><li>Statický web bez build kroku, fotky zmenšené pro rychlé načtení na mobilu.</li></ul>",
        "service": "/tvorba-webu", "updated": "2026-12-14",
    },
    "extreme-line": {
        "name": "Extreme Line", "img": "work-extremeline.jpg", "url": "https://extremeline.cz",
        "short": "Dvojjazyčný web pro výškové práce lanovým přístupem",
        "title": "Extreme Line: dvojjazyčný web pro výškové práce",
        "desc": "Reference: česko-anglický web pro Extreme Line s.r.o., opravy fasád a údržbu budov lanovým přístupem bez lešení.",
        "lede": "Extreme Line opravuje fasády a udržuje budovy z lana, bez lešení. Web měl stejně jasně oslovit českého správce budovy i zahraničního klienta.",
        "facts": [("Klient", "Extreme Line s.r.o."), ("Obor", "Výškové práce, lanový přístup"),
                  ("Jazyky webu", "Čeština, angličtina"), ("Co jsem dělal", "Návrh, kód, spuštění")],
        "task": "<p>Lanový přístup je pro spoustu lidí neznámá věc. Web musel vysvětlit, proč je levnější a rychlejší než lešení, ukázat konkrétní služby a vést k poptávce. A celé to ve dvou jazycích.</p>",
        "solution": "<ul><li>Tmavý, technický vzhled, který sedí k práci ve výškách.</li><li>Sekce, která srovnává lanový přístup s lešením a plošinami: rychlejší start, nižší náklady, menší omezení provozu budovy.</li><li>Osm služeb od oprav fasád a spár po čištění oken a kontrolu střešních kotev.</li><li>Přepínač CZ/EN na každé stránce a tlačítko pro nezávaznou poptávku stále na očích.</li></ul>",
        "service": "/web-pro-remeslniky", "updated": "2026-12-14",
    },
    "ms-vrchlickeho": {
        "name": "MŠ Vrchlického", "img": "work-msvrchlickeho.jpg", "url": "https://msvrchlickeho80.cz",
        "short": "Web mateřské školy s vlastní administrací",
        "title": "MŠ Vrchlického Sokolov: nový web školky s administrací",
        "desc": "Reference: redesign webu Mateřské školy Sokolov, Vrchlického 80. Přechod z Webnode na vlastní web s administrací jídelníčku, akcí, aktualit a dokumentů.",
        "lede": "Mateřská škola v Sokolově měla web na Webnode, ve kterém rodiče hledali informace dlouho. Nový web jim je ukáže hned a školka si obsah spravuje sama.",
        "facts": [("Klient", "Mateřská škola Sokolov, Vrchlického 80"), ("Typ zakázky", "Redesign, přechod z Webnode"),
                  ("Rozsah", "11 stránek a administrace"), ("Technologie", "Statické HTML, Cloudflare Workers a R2")],
        "task": "<p>Rodiče potřebují rychle najít jídelníček, akce, zápis a dokumenty. Školka chtěla aktuality a jídelníček přidávat sama, bez volání správci webu. A protože jde o veřejnou instituci, záleželo i na ochraně údajů.</p>",
        "solution": "<ul><li>Nová struktura: o školce, vzdělávání, pro rodiče, jídelna, aktuality, akce, dokumenty a kontakt.</li><li>Na úvodní stránce rozcestník na to, co rodiče hledají nejčastěji: jídelníček, kalendář akcí a zápis.</li><li>Vlastní administrace, ve které školka upravuje jídelníček, fotky jídel, kalendář akcí, aktuality i dokumenty.</li><li>Každé uložení se zálohuje, takže jde vrátit starší verzi.</li><li>Fonty uložené přímo na webu, bez načítání z Googlu.</li><li>Všechny texty, fotky a dokumenty převzaté z původního webu.</li></ul>",
        "service": "/redesign-webu", "updated": "2026-12-14",
    },
    "plynoservis-wilkes": {
        "name": "Plynoservis Wilkes", "img": "work-wilkes.jpg", "url": "https://plynoservis-wilkes.cz",
        "short": "Web servisu plynových kotlů, který vede k telefonátu",
        "title": "Plynoservis Wilkes: web servisu plynových kotlů",
        "desc": "Reference: web pro Plynoservis Petr Wilkes, servis a opravy plynových kotlů v oblasti Poděbrady, Nymburk, Kolín a Praha. Navržený tak, aby vedl k zavolání.",
        "lede": "Plynoservis Wilkes opravuje a servisuje plynové kotle v oblasti Poděbrady, Nymburk, Kolín a Praha. Web má jediný úkol: dostat člověka s poruchou kotle k telefonu.",
        "facts": [("Klient", "Plynoservis Petr Wilkes, Poděbrady"), ("Obor", "Servis, opravy a montáže plynových spotřebičů"),
                  ("Co jsem dělal", "Návrh, kód, spuštění"), ("Technologie", "Next.js na Cloudflare")],
        "task": "<p>Kdo hledá servis kotle, většinou ho tlačí čas. Nechce číst, chce vědět, jestli firma dělá jeho značku, jestli přijede do jeho oblasti a jaké má číslo.</p>",
        "solution": "<ul><li>Jednostránkový web, kde je telefon v hlavičce, v úvodu, v pásu s údaji, v kontaktu i v patičce. Na mobilu stačí klepnout.</li><li>Hned v úvodu značky, pro které je servis autorizovaný: Vaillant, Protherm, Viessmann, Bosch a Junkers.</li><li>Oblast působnosti napsaná jasně: Poděbrady, Nymburk, Kolín, Praha.</li><li>Kontaktní formulář bez serveru: poskládá zprávu a otevře ji v e-mailu zákazníka, takže nic nemůže potichu zmizet.</li><li>Na webu jsou jen údaje, které firma potvrdila. Žádné vymyšlené roky praxe ani ceny.</li></ul>",
        "service": "/web-pro-remeslniky", "updated": "2026-12-14",
    },
    "oblaca": {
        "name": "Oblaca", "img": "work-oblaca.jpg", "url": "https://oblaca-navrh.mrakodrap.workers.dev",
        "short": "Čtyřjazyčný web s administrací pro obchodní firmu",
        "title": "Oblaca: čtyřjazyčný web s administrací zboží",
        "desc": "Reference: web pro obchodní společnost Oblaca s.r.o. ve čtyřech jazycích, s vlastní administrací nabídky a poptávky zboží.",
        "lede": "Oblaca nakupuje a prodává zboží po celém světě. Nabídka se pořád mění, takže firma potřebovala web, který si upraví sama, a to ve čtyřech jazycích.",
        "facts": [("Klient", "Oblaca s.r.o."), ("Obor", "Mezinárodní obchod"),
                  ("Jazyky webu", "Čeština, angličtina, němčina, polština"), ("Co jsem dělal", "Návrh, kód, administrace")],
        "task": "<p>Zboží přichází a odchází po týdnech. Kdyby každou změnu musel dělat vývojář, web by byl pořád pozadu. Navíc obchodní partneři jsou z různých zemí.</p>",
        "solution": "<ul><li>Aktuální nabídka a aktuální poptávka jako přehledné karty se stavem, balením, původem a fotkami.</li><li>Detail každé položky s parametry a fotkami.</li><li>Vlastní administrace, ve které firma přidává, upravuje a maže zboží.</li><li>Čtyři jazyky s přepínačem vlajkami.</li><li>Bez košíku a registrace: zákazník rovnou napíše poptávku.</li></ul>",
        "service": "/tvorba-webu", "updated": "2026-12-14",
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
            + block("Zadání", nb(r["task"]))
            + block("Řešení", nb(r["solution"]))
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
    desc = "Weby, které jsem navrhl a naprogramoval pro klienty: řemeslníci, servisní firmy, mateřská škola i mezinárodní obchod. U každého zadání a řešení."
    body = (block("Weby pro klienty", ref_cards(list(REFS)), "")
            + block("Fotky, videa a kampaně",
                    "<p>Kromě webů dělám produktové fotky, videa a kreativy do kampaní. Pro koho a jak, je na stránce "
                    "<a href=\"/produktove-fotky-a-videa\">Produktové fotky a videa</a>.</p>"))
    parts = {"hasPart": [{"@id": f"{SITE}/reference/{s}#work"} for s in REFS]}
    return path, page(path=path, title="Reference: weby pro firmy | Tadeáš Ujváry", desc=desc,
                      h1="Reference: weby pro firmy",
                      lede="Weby, které jsem navrhl a naprogramoval pro klienty. U každého najdete zadání a řešení.",
                      crumbs=[("Reference", path)], body=body, schema=[], nav="/reference/",
                      page_type="CollectionPage", webpage_extra=parts), UPDATED[path]

# ---------------------------------------------------------------- services

def build_services():
    out = []

    # 1. tvorba webu
    path = "/tvorba-webu"
    faq = [
        ("Děláte weby i mimo Karlovarský kraj?", "Ano. Sídlím v Karlových Varech, ale většina domluvy běží přes e-mail, telefon a videohovor. Například Plynoservis Wilkes je z Poděbrad."),
        ("Proč ne WordPress?", "WordPress se hodí na velké blogy a weby s mnoha redaktory. Firemní web většinou potřebuje být rychlý, přehledný a bez starostí s aktualizacemi pluginů. Víc v článku <a href=\"/blog/web-na-miru-nebo-wordpress\">Web na míru, nebo WordPress?</a>"),
        ("Budu si moct web upravovat sám?", "Když to dává smysl, dostanete administraci jen na to, co se mění: aktuality, jídelníček, nabídku zboží. Mateřská škola v Sokolově si tak sama spravuje jídelníček i akce."),
        ("Kolik web stojí?", "Záleží na rozsahu. Pošlete pár vět o firmě a o tom, co má web umět, a dostanete nabídku s pevnou cenou. Co cenu ovlivňuje, popisuju v článku <a href=\"/blog/co-ovlivnuje-cenu-webu\">Co ovlivňuje cenu webu</a>."),
        ("Postaráte se i o doménu a vyhledávače?", "Ano. Web spustím na vaší doméně a přihlásím ho do Google Search Console a Seznam Webmaster, aby ho vyhledávače co nejdřív našly."),
    ]
    desc = "Tvorba webových stránek na míru pro firmy z celé ČR. Psané od nuly, bez šablon a bez WordPressu. Návrh, kód i spuštění v jedněch rukou."
    body = (block("Co dostanete", "<ul><li><strong>Návrh dřív než kód.</strong> Nejdřív vyřešíme strukturu a vzhled, programovat se začne až potom.</li><li><strong>Rychlý web na mobilu i počítači.</strong> Žádné zbytečné pluginy ani těžké šablony.</li><li><strong>Základ pro vyhledávače.</strong> Titulky, popisy, strukturovaná data, sitemap a napojení na Google i Seznam.</li><li><strong>Administrace tam, kde ji potřebujete.</strong> Aktuality, jídelníček nebo nabídku zboží si upravíte sami.</li><li><strong>Víc jazyků.</strong> Dělal jsem weby ve dvou i čtyřech jazycích.</li><li><strong>Spuštění na vaší doméně</strong> s HTTPS a měřením návštěvnosti bez cookie lišty.</li></ul>")
            + block("Jak to probíhá", "<ol><li>Napíšete pár vět o firmě a o tom, co má web umět.</li><li>Pošlu návrh řešení a cenovou nabídku, nezávazně.</li><li>Navrhnu vzhled a strukturu a doladíme je spolu.</li><li>Web naprogramuju a ukážu vám ho na testovací adrese.</li><li>Spustím ho na vaší doméně a přihlásím do vyhledávačů.</li></ol><p>Celou dobu mluvíte se mnou, s tím, kdo na webu opravdu pracuje. Žádný obchodník ani předávání mezi lidmi.</p>")
            + block("Odkud jsou klienti", "<p>Sídlím v Karlových Varech, ale pracuju pro firmy z celé republiky. Kolotoče Janeček jezdí po celém Česku, Plynoservis Wilkes je z Poděbrad a Oblaca obchoduje po celém světě. Osobně se potkat nemusíme, stačí e-mail a telefon.</p>")
            + block("Co od vás budu potřebovat", nb("<p>Pár vět o firmě, texty v bodech, fotky z vaší práce, logo a přístup k doméně. Když něco chybí, doplníme to postupně. Podrobně v článku <a href=\"/blog/co-pripravit-pred-tvorbou-webu\">Co si připravit, než si objednáte web</a>.</p>"))
            + block("Platba a připomínky", nb("<p>Cenu znáte předem z nabídky. Na začátku můžu chtít zálohu, zpravidla nejvýš polovinu ceny. Zbytek zaplatíte po předání webu. Faktury mají zpravidla splatnost 14 dní. V ceně jsou zpravidla dvě kola připomínek.</p>"))
            + block("Jak dlouho to trvá", nb("<p>Orientační termín dodání najdete v nabídce. Když podklady dorazí později, termín se o odpovídající dobu posune.</p>"))
            + block("Po spuštění", nb("<p>Web vám můžu dál spravovat a dělat drobné úpravy. Doména zůstává vaše. Na co si u domény a hostingu dát pozor, píšu v článku <a href=\"/blog/domena-a-hosting\">Doména a hosting: co si pohlídat</a>.</p>"))
            + block("Reference", ref_cards(["kolotoce-janecek", "extreme-line", "oblaca"]) + '<p style="margin-top:28px"><a class="ul" href="/reference/">Všechny reference</a></p>', "")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Tvorba webových stránek na míru", desc, "Tvorba webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Tvorba webových stránek na míru pro firmy | Tadeáš Ujváry", desc=desc,
                           h1="Tvorba webových stránek na míru",
                           lede="Firemní webové stránky psané od nuly, bez šablon a bez WordPressu. Navrhnu je, naprogramuju a spustím na vaší doméně. Pro firmy z celé republiky, většinou na dálku.",
                           crumbs=[("Tvorba webových stránek", path)], body=body, schema=schema, nav=path)))

    # 2. web pro remeslniky
    path = "/web-pro-remeslniky"
    faq = [
        ("Nemám dobré fotky, nevadí to?", "Stačí fotky z telefonu přímo z práce. Vyberu ty použitelné a upravím je. Reálná fotka vaší práce prodává líp než fotobanka."),
        ("Potřebuju vůbec web, když mám Facebook?", "Facebook ve vyhledávání skoro nenajdete a příspěvky rychle zapadnou. Web s jasným oborem a oblastí působnosti vás ukáže lidem, kteří zrovna hledají řemeslníka."),
        ("Dá se web najít v jiných městech, než kde sídlím?", "Ano, když je oblast působnosti napsaná na webu i ve strukturovaných datech a máte vyplněný firemní profil na Googlu a na Firmy.cz. S obojím pomůžu."),
    ]
    desc = "Web pro řemeslníky, servisy a stavební firmy. Telefon hned nahoře, jasný obor a oblast, reálné fotky práce. Weby pro řemeslníky z celé ČR."
    body = (block("Co web řemeslníka potřebuje", "<ul><li><strong>Telefon hned nahoře</strong> a na mobilu jako tlačítko, které rovnou vytočí číslo.</li><li><strong>Obor a oblast hned v úvodu.</strong> Návštěvník do pár vteřin pozná, jestli děláte to, co potřebuje, a jestli k němu přijedete.</li><li><strong>Reálné fotky práce</strong> místo fotobanky.</li><li><strong>Služby v bodech</strong>, bez dlouhých odstavců.</li><li><strong>Jen ověřené údaje.</strong> Značky, certifikace a roky praxe jen tehdy, když jsou pravda.</li><li><strong>Jednoduchý kontakt.</strong> Telefon, e-mail a krátký formulář bez zbytečných polí.</li></ul><p>Podrobný seznam je v článku <a href=\"/blog/co-ma-mit-web-remeslnika\">Co má mít web řemeslníka</a>.</p>")
            + block("Ukázky", "<h3>Plynoservis Wilkes</h3><p>Servis plynových kotlů v oblasti Poděbrady, Nymburk, Kolín a Praha. Telefon je na webu pětkrát, hned v úvodu jsou značky, pro které je servis autorizovaný. <a href=\"/reference/plynoservis-wilkes\">Celá reference</a></p><h3>Extreme Line</h3><p>Výškové práce lanovým přístupem, web česky i anglicky. Vysvětluje, proč je lano levnější než lešení, a vede k poptávce. <a href=\"/reference/extreme-line\">Celá reference</a></p><h3>Kolotoče Janeček</h3><p>Pouťové atrakce po celé ČR. Katalog atrakcí, fotky z akcí a poptávka na jednom místě. <a href=\"/reference/kolotoce-janecek\">Celá reference</a></p>")
            + block("Aby vás našli", "<p>K webu nastavím to, co rozhoduje o tom, jestli vás lidé najdou: oblast působnosti v textu i ve strukturovaných datech, přihlášení do Google Search Console a Seznam Webmaster a rychlé načítání na mobilu. Poradím i s firemním profilem na Googlu a na Firmy.cz, které jsou pro řemeslníky stejně důležité jako web.</p>")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Web pro řemeslníky a servisní firmy", desc, "Tvorba webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Web pro řemeslníky a servisní firmy | Tadeáš Ujváry", desc=desc,
                           h1="Web pro řemeslníky a servisní firmy",
                           lede="Zákazník s rozbitým kotlem nebo zatékající fasádou nechce číst. Chce za pár vteřin vědět, co děláte, kde a jak vám zavolat. Takové weby stavím.",
                           crumbs=[("Web pro řemeslníky", path)], body=body, schema=schema, nav="/tvorba-webu")))

    # 3. redesign
    path = "/redesign-webu"
    faq = [
        ("Přijdu o pozice ve vyhledávání?", "Ne, když se to udělá správně. Staré adresy přesměruju na nové a nový web přihlásím do Google Search Console a Seznam Webmaster."),
        ("Musím dodat nové texty a fotky?", "Nemusíte. Převezmu všechno, co na starém webu je, a texty učešu. Nové fotky jsou bonus, ne podmínka."),
        ("Co se stane se starým webem?", "Běží dál, dokud nový není hotový a schválený. Pak jen přepneme doménu, takže web ani na chvíli nezmizí."),
    ]
    desc = "Redesign webu a přechod z WordPressu, Webnode nebo Wixu na rychlý web na míru. Převezmu obsah, přesměruju staré adresy a nepřijdete o pozice ve vyhledávání."
    body = (block("Kdy dává redesign smysl", "<ul><li>Web se na mobilu načítá dlouho nebo se rozpadá.</li><li>Vypadá staře a stydíte se ho poslat zákazníkovi.</li><li>Nedá se snadno upravit, nebo se bojíte aktualizovat pluginy.</li><li>Platíte za stavebnici, která vás omezuje.</li><li>Lidé na web chodí, ale neozývají se.</li></ul>")
            + block("Jak postupuju", "<ol><li>Projdu současný web a sepíšu všechno, co na něm je: stránky, texty, fotky, dokumenty.</li><li>Navrhnu novou strukturu, ve které se návštěvník rychle zorientuje.</li><li>Převezmu obsah a texty zkrátím tam, kde je to potřeba.</li><li>Staré adresy přesměruju na nové, aby nezmizely odkazy ani pozice ve vyhledávání.</li><li>Nový web spustím na stejné doméně a přihlásím ho do vyhledávačů.</li></ol>")
            + block("Příklad: z Webnode na vlastní web", "<p>Mateřská škola Sokolov, Vrchlického 80 měla web na Webnode. Nový web má 11 přehledných stránek a vlastní administraci, ve které si školka sama upravuje jídelníček, akce, aktuality a dokumenty. Všechen obsah ze starého webu se přenesl. <a href=\"/reference/ms-vrchlickeho\">Celá reference</a></p>")
            + block("Příklad: stěhování webu", "<p>Někdy není potřeba nový vzhled, jen web dostat jinam. Firmě ATP HEAT jsem web přestěhoval na nový hosting, zkontroloval ho kvůli bezpečnostním zranitelnostem a převedl na aktuální PHP. Jednatel firmy to popsal takhle:</p><figure class=\"quote\"><blockquote><p>„Odezvu webu zkrátil z přibližně 2 sekund na necelou desetinu. Celý přesun proběhl bez výpadku webu i pošty. Oceňuji, že každý krok srozumitelně vysvětlil, hlídal bezpečnost přístupů a na závěr předal přehlednou dokumentaci. Spolupráci můžu doporučit.“</p></blockquote><figcaption><span><b>Tomáš Prantl</b>, jednatel, ATP HEAT s.r.o.</span></figcaption></figure>")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Redesign webu", desc, "Redesign webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Redesign webu a přechod z WordPressu nebo stavebnice | Tadeáš Ujváry", desc=desc,
                           h1="Redesign webu",
                           lede="Máte web na WordPressu, Webnode nebo jiné stavebnici a nechcete ho ukazovat zákazníkům? Udělám nový, rychlý a přehledný. Všechno důležité ze starého převezmu.",
                           crumbs=[("Redesign webu", path)], body=body, schema=schema, nav="/tvorba-webu")))

    # 4. automatizace
    path = "/automatizace"
    faq = [
        ("Co je n8n?", "Nástroj na propojování aplikací do automatických postupů. Podobá se Zapieru nebo Make, ale může běžet na vlastním serveru, takže data zůstanou u vás."),
        ("Nahradí AI zaměstnance?", "Ne. Vezme jim opakovanou práci: roztřídí e-maily, připraví návrh odpovědi, vytáhne údaje z faktury. Rozhoduje dál člověk."),
        ("Jak zjistím, jestli se automatizace vyplatí?", "Napište, co ve firmě děláte pořád dokola a jak dlouho to trvá. Řeknu vám, co jde automatizovat a kolik práce to ušetří."),
    ]
    desc = "Automatizace pro firmy přes n8n a AI. Poptávky, e-maily, faktury a tabulky propojené tak, aby opakovaná práce běžela sama. Pro firmy z celé ČR."
    body = (block("Co jde automatizovat", "<p>Pár příkladů, co se ve firmách dělá ručně a nemusí:</p><ul><li>Poptávka z webu se sama zapíše do tabulky nebo CRM a vám přijde upozornění do telefonu.</li><li>AI roztřídí příchozí e-maily a k běžným dotazům připraví návrh odpovědi. Vy ji jen schválíte.</li><li>Faktury z e-mailu se uloží do správné složky a údaje se přepíšou do tabulky.</li><li>Popisky produktů pro e-shop napíše AI podle parametrů a vy je jen zkontrolujete.</li></ul>")
            + block("Na čem stavím", "<p>Automatizace skládám v <strong>n8n</strong>, propojuju e-mail, Google tabulky, CRM a AI modely. Když je potřeba vlastní aplikace, píšu ji v Next.js a provozuju na Cloudflare.</p>")
            + block("Moje vlastní projekty", "<p>Automatizace a AI zkouším v ostrém provozu na vlastních produktech:</p><ul><li><strong>MyLeady</strong> hlídá inzeráty samoprodejců, ocení nemovitost vůči trhu a připraví makléři oslovení.</li><li><strong>CopyCzech</strong> píše popisky produktů a SEO texty pro české e-shopy, včetně hromadných XML feedů pro Heureku a Zboží.cz.</li></ul>")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Automatizace a AI pro firmy", desc, "Automatizace podnikových procesů"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Automatizace pro firmy přes n8n a AI | Tadeáš Ujváry", desc=desc,
                           h1="Automatizace a AI pro firmy",
                           lede="Práci, kterou dnes někdo dělá ručně pořád dokola, nechám běžet samu. Propojím e-maily, tabulky, CRM a AI přes n8n.",
                           crumbs=[("Automatizace a AI", path)], body=body, schema=schema, nav="/tvorba-webu")))

    # 4b. aplikace na miru
    path = "/aplikace-na-miru"
    faq = [
        ("Kolik aplikace stojí?", "Záleží na tom, co má umět. Po krátkém hovoru vám pošlu nabídku s cenou. Začít se dá malou první verzí s tím nejdůležitějším a další věci přidávat postupně."),
        ("Musím si něco instalovat?", "Ne. Aplikace běží v prohlížeči na mobilu i v počítači. Na telefonu si ji přidáte na plochu a otevírá se jako běžná aplikace, bez App Storu a Google Play."),
        ("Komu patří data?", "Vám. Data jsou zálohovaná a kdykoliv je můžete vyexportovat, třeba do Excelu."),
        ("Je to jen pro řemeslníky?", "Ne. Stejně to funguje pro salony, autoservisy, úklidové firmy, e-shopy nebo kancelář. Všude, kde se něco eviduje ručně a pořád dokola."),
        ("Už používám fakturační program. Musím ho opustit?", "Nemusíte. Pokud vám stačí faktury, hotový program jako Fakturoid nebo iDoklad vám klidně doporučím. Aplikaci na míru se dá na takový program napojit, aby se nic nepřepisovalo dvakrát."),
    ]
    desc = "Aplikace na míru pro řemeslníky a malé firmy: zakázky, cenové nabídky a faktury z mobilu, fotky, připomínky servisů a revizí, objednávky z webu. Pro firmy z celé ČR."
    body = (block("Co může aplikace umět", "<ul><li><strong>Nabídka a faktura z mobilu.</strong> U zákazníka nakliknete práci a materiál, přidáte fotky a pošlete hotové PDF. Když souhlasí, jedním klepnutím z nabídky uděláte fakturu.</li><li><strong>Zakázky na jednom místě.</strong> Adresa, kontakt, stav, poznámky a fotky před a po. Žádné hledání v Excelu, WhatsAppu a papírech.</li><li><strong>Připomínky.</strong> Kdy komu končí servis nebo revize, na kterou nabídku zákazník ještě neodpověděl, která faktura není zaplacená.</li><li><strong>Objednávky z webu.</strong> Zákazník vyplní formulář nebo si vybere termín v kalendáři, přiloží fotku problému a vy to máte rovnou v aplikaci.</li><li><strong>Lidé v terénu.</strong> Každý vidí svoje zakázky na den, zapíše hodiny a materiál a nafotí hotovou práci. Vy máte přehled bez telefonování.</li><li><strong>Sklad a materiál.</strong> Co máte na skladě, co dochází a co je potřeba objednat.</li></ul><p>Aplikace nemusí umět všechno. Udělám jen to, co opravdu použijete.</p>")
            + block("Proč na míru", "<p>Velké programy umí stovky funkcí a vy jich použijete pět. Aplikace na míru má jen ty obrazovky, které potřebujete, a pojmenované tak, jak mluvíte ve vaší firmě. Nemusíte se ji učit a nemusíte měnit to, jak pracujete.</p><p>Pokud vám stačí faktury, řeknu vám to rovnou a doporučím hotový fakturační program. Ušetříte.</p>")
            + block("Jak postupuju", "<ol><li>Zavoláme si nebo se potkáme a popíšete mi, jak teď pracujete a co vás zdržuje.</li><li>Navrhnu obrazovky a pošlu klikací návrh, který si vyzkoušíte v telefonu.</li><li>Postavím první verzi s tím nejdůležitějším a vyzkoušíte ji v práci.</li><li>Podle zkušeností ji doladíme a další funkce přidáváme, až když dávají smysl.</li></ol>")
            + block("Na čem stavím", "<p>Aplikace píšu jako webové aplikace v <strong>Next.js</strong> s databází v <strong>Supabase</strong> a provozuju je na <strong>Cloudflare</strong>. Fungují v mobilu i v počítači, data jsou zálohovaná a přístup mají jen lidé, kterým ho dáte. Opakovanou práci kolem aplikace, třeba e-maily nebo tabulky, umím napojit přes <a href=\"/automatizace\">automatizace v n8n</a>.</p>")
            + block("Moje vlastní projekty", "<ul><li><strong>MyLeady</strong> hlídá inzeráty samoprodejců, ocení nemovitost vůči trhu a připraví makléři oslovení.</li><li><strong>CopyCzech</strong> píše popisky produktů a SEO texty pro české e-shopy, včetně hromadných XML feedů pro Heureku a Zboží.cz.</li></ul>")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Aplikace na míru pro řemeslníky a malé firmy", desc, "Vývoj softwaru na míru"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Aplikace na míru pro řemeslníky a malé firmy | Tadeáš Ujváry", desc=desc,
                           h1="Aplikace na míru pro řemeslníky a malé firmy",
                           lede="Zakázky, nabídky, faktury, fotky a termíny v jedné aplikaci v mobilu i v počítači. Udělám ji podle toho, jak opravdu pracujete, takže se nemusíte učit velký program.",
                           crumbs=[("Aplikace na míru", path)], body=body, schema=schema, nav="/tvorba-webu")))

    # 5. produktove fotky a videa
    path = "/produktove-fotky-a-videa"
    faq = [
        ("Co od vás potřebuju?", "Obyčejnou fotku produktu, klidně z telefonu na bílém pozadí. Z ní vznikne scéna nebo video."),
        ("Pro jaké sítě videa děláte?", "Pro Instagram, Facebook i TikTok a kreativy do reklam na Metě a Googlu ve všech potřebných formátech."),
        ("Je to AI?", "Ano, vizuály a videa vznikají pomocí AI z vašich skutečných produktových fotek. Produkt zůstává takový, jaký je, mění se scéna kolem něj."),
    ]
    desc = "Produktové fotky a videa pro e-shopy a sociální sítě bez fotostudia. Z jedné fotky produktu reklamní vizuál nebo video. Klienti z celé ČR."
    body = (block("Co dodávám", "<ul><li>Produktové fotky na web a do e-shopu.</li><li>Krátká videa na sociální sítě.</li><li>Kreativy do kampaní pro Meta i Google ve všech formátech.</li></ul><p>Z jedné obyčejné fotky produktu vznikne scéna, která by jinak znamenala pronájem ateliéru, fotografa a stylistu. Ukázky jsou na webu <a href=\"https://ujvary-studio.mrakodrap.workers.dev\" target=\"_blank\" rel=\"noopener\">Ujváry Studio</a>.</p>")
            + block("Pro koho jsem pracoval", "<p>Dr. Jungle, Auto Stojčín, FRUWE, Jsemfit.cz a Vitestin (NATURA IMUNECO).</p>")
            + block("Co říká klient", "<p>Pro Auto Stojčín, prodejce minibagrů a mininakladačů značky HYSOONEX, dělám produktové fotky. Ředitel firmy to popsal takhle:</p><figure class=\"quote\"><blockquote><p>„Musím konstatovat, že spolupráce probíhá perfektně. Úroveň odvedené práce je suprová, domluva parádní – je třeba si vždy říci přesně, co je třeba udělat, a ceny jsou rozumné. Takovou spolupráci bych doporučil všem.“</p></blockquote><figcaption><span><b>Petr Slouka</b>, ředitel, Auto Stojčín s.r.o.</span></figcaption></figure>")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Produktové fotky a videa", desc, "Produktová fotografie a video"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Produktové fotky a videa pro e-shopy bez fotostudia | Tadeáš Ujváry", desc=desc,
                           h1="Produktové fotky a videa pro e-shopy bez fotostudia",
                           lede="Z běžné fotky produktu udělám reklamní vizuál nebo krátké video na web a sítě. Bez ateliéru a bez focení.",
                           crumbs=[("Produktové fotky a videa", path)], body=body, schema=schema, nav="/tvorba-webu",
                           hero_img="work-aivideo.jpg")))

    # 6. web pro skoly a skolky
    path = "/web-pro-skoly-a-skolky"
    faq = [
        ("Zvládneme si web spravovat sami?", "Ano. Administrace je udělaná jen na to, co škola opravdu mění: jídelníček, akce, aktuality a dokumenty. Vyplníte krátký formulář a uložíte, nic dalšího není potřeba umět."),
        ("Máme web na Webnode. Přijdeme o obsah?", "Nepřijdete. Texty, fotky i dokumenty ze starého webu převezmu a roztřídím do nové struktury. Tak vznikl i web Mateřské školy Sokolov, Vrchlického 80."),
        ("Co když něco omylem smažeme?", "U webu pro MŠ Vrchlického se každé uložení v administraci zálohuje, takže jde vrátit starší verzi."),
        ("Načítá web něco z cizích serverů?", "Jen to, co je nutné. Fonty ukládám přímo na web a návštěvnost měřím bez cookies, takže není potřeba cookie lišta."),
    ]
    desc = "Web pro mateřskou školu, základní školu nebo spolek. Rodiče rychle najdou jídelníček, akce a dokumenty a škola si obsah spravuje sama, bez volání správci."
    body = (block("Co rodiče na webu školy hledají", "<p>Rodič většinou otevře web školky z telefonu a chce jednu konkrétní věc. Proto ji má najít na jedno klepnutí z úvodní stránky:</p><ul><li><strong>Jídelníček</strong> na tento týden.</li><li><strong>Akce a termíny</strong>: besídky, výlety, ředitelská volna, zápis.</li><li><strong>Aktuality</strong> od vedení školy.</li><li><strong>Dokumenty</strong>: školní řád, přihlášky, formuláře ke stažení.</li><li><strong>Kontakt</strong> na třídy, jídelnu a vedení.</li></ul>")
            + block("Co potřebuje škola", "<ul><li><strong>Vlastní administraci.</strong> Jídelníček, akce, aktuality a dokumenty si upravíte sami během pár minut.</li><li><strong>Zálohy.</strong> Když se něco přepíše omylem, jde se vrátit ke starší verzi.</li><li><strong>Přehlednou strukturu.</strong> Rodič, který na web přijde poprvé, se nesmí ztratit v menu.</li><li><strong>Rychlé načítání na mobilu</strong>, kde si web prohlíží většina rodičů.</li><li><strong>Ohled na soukromí.</strong> Fonty uložené na webu a měření návštěvnosti bez cookies.</li></ul>")
            + block("Příklad: Mateřská škola Sokolov, Vrchlického 80", "<p>Školka měla web na Webnode a rodiče v něm informace hledali dlouho. Nový web má 11 stránek: o školce, vzdělávání, pro rodiče, jídelna, aktuality, akce, dokumenty a kontakt. Na úvodní stránce je rozcestník na jídelníček, kalendář akcí a zápis.</p><p>Školka si v administraci sama upravuje jídelníček včetně fotek jídel, kalendář akcí, aktuality i dokumenty. Všechen obsah z původního webu se přenesl. <a href=\"/reference/ms-vrchlickeho\">Celá reference</a></p>")
            + block("Jak přechod probíhá", "<ol><li>Projdu současný web a sepíšu, co na něm je.</li><li>Navrhnu novou strukturu a vzhled a doladíme je spolu.</li><li>Převezmu texty, fotky a dokumenty.</li><li>Ukážu vám web na testovací adrese a vysvětlím administraci.</li><li>Přepnu doménu. Starý web běží do poslední chvíle, takže rodiče nic nepoznají.</li></ol>")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Web pro školy a školky", desc, "Tvorba webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Web pro školy a mateřské školy s administrací | Tadeáš Ujváry", desc=desc,
                           h1="Web pro školy a školky",
                           lede="Web, na kterém rodiče hned najdou jídelníček, akce a dokumenty. A který si škola spravuje sama, bez volání správci.",
                           crumbs=[("Web pro školy a školky", path)], body=body, schema=schema, nav="/tvorba-webu",
                           hero_img="work-msvrchlickeho.jpg")))

    # 7. vicejazycny web
    path = "/vicejazycny-web"
    faq = [
        ("Kolik jazyků web zvládne?", "Kolik potřebujete. Dělal jsem web ve dvou jazycích pro Extreme Line a ve čtyřech pro Oblaca: česky, anglicky, německy a polsky."),
        ("Přeložíte texty?", "Do angličtiny ano. U dalších jazyků doporučuju překlad od rodilého mluvčího nebo překladatele, hotové texty pak do webu zapracuju."),
        ("Stačí automatický překlad v prohlížeči?", "Na čtení ano, na obchod ne. Automaticky přeloženou stránku vyhledávače v cizím jazyce nenabídnou a překlad oboru bývá nepřesný. Vlastní jazyková verze působí důvěryhodněji."),
        ("Najdou cizí verzi zahraniční vyhledávače?", "Ano, když má každá jazyková verze vlastní adresu a web vyhledávačům řekne, které stránky k sobě patří. U webu Extreme Line je to tak nastavené pro češtinu i angličtinu."),
    ]
    desc = "Vícejazyčný web pro firmy se zahraničními zákazníky. Každý jazyk na vlastní adrese, přepínač na každé stránce a správné nastavení pro vyhledávače."
    body = (block("Kdy se další jazyk vyplatí", "<ul><li>Máte zákazníky nebo partnery v zahraničí a píšou vám anglicky nebo německy.</li><li>Působíte v příhraničí a část zákazníků přijíždí z Německa nebo Polska.</li><li>Sháníte zakázky pro zahraniční firmy, které v Česku hledají dodavatele.</li><li>Zahraniční klient si vás chce ověřit a český web mu nic neřekne.</li></ul>")
            + block("Jak vícejazyčný web stavím", "<ul><li><strong>Každý jazyk má vlastní adresu.</strong> Vyhledávače tak jazykové verze zaindexují zvlášť a nabídnou tu správnou.</li><li><strong>Přepínač jazyka na každé stránce.</strong> Návštěvník zůstane na stejné stránce, jen v jiném jazyce.</li><li><strong>Označení jazykových verzí pro vyhledávače</strong> (hreflang), aby Němec nedostal českou stránku.</li><li><strong>Přeložené i to, co není vidět:</strong> titulky, popisy pro vyhledávače, popisky obrázků a formuláře.</li><li><strong>Texty na míru délce.</strong> Německý text bývá delší než český, vzhled s tím musí počítat.</li></ul>")
            + block("Ukázky", "<h3>Extreme Line</h3><p>Výškové práce lanovým přístupem, web česky a anglicky. Přepínač CZ/EN je na každé stránce. <a href=\"/reference/extreme-line\">Celá reference</a></p><h3>Oblaca</h3><p>Obchodní firma s partnery z různých zemí. Web je česky, anglicky, německy a polsky a firma si nabídku zboží upravuje sama v administraci. <a href=\"/reference/oblaca\">Celá reference</a></p>")
            + block("Na co si dát pozor", "<p>Nejčastější chyba je přeložit jen úvodní stránku a zbytek nechat česky. Zahraniční návštěvník pak skončí po prvním kliknutí. Lepší je mít v cizím jazyce méně stránek, ale celé: úvod, služby, kontakt.</p><p>Druhá chyba je vlajka jako jediné označení jazyka. Angličtinu čtou i lidé mimo Británii, proto k vlajce patří i zkratka nebo název jazyka.</p>")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Vícejazyčný web", desc, "Tvorba webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Vícejazyčný web pro firmy: čeština, angličtina, němčina | Tadeáš Ujváry", desc=desc,
                           h1="Vícejazyčný web",
                           lede="Web ve dvou i více jazycích pro firmy, které mají zákazníky a partnery v zahraničí. Tak, aby ho našly i zahraniční vyhledávače.",
                           crumbs=[("Vícejazyčný web", path)], body=body, schema=schema, nav="/tvorba-webu",
                           hero_img="work-extremeline.jpg")))

    # 8. tvorba webu Karlovy Vary
    path = "/tvorba-webu-karlovy-vary"
    faq = [
        ("Můžeme se potkat osobně?", "Ano. Sídlím v Karlových Varech, takže s firmami z Varů a okolí se rád sejdu. Když je to pro vás pohodlnější, vyřešíme všechno e-mailem a po telefonu."),
        ("Děláte weby i pro firmy ze Sokolova, Chebu nebo Ostrova?", "Ano, pro celý Karlovarský kraj. Pro Mateřskou školu Sokolov, Vrchlického 80 jsem dělal nový web s administrací."),
        ("Pomůžete i s Googlem a Firmy.cz?", "Ano. Web přihlásím do Google Search Console a Seznam Webmaster a poradím s firemním profilem na Googlu a zápisem na Firmy.cz. U místních firem je to stejně důležité jako web."),
        ("Kolik web stojí?", "Záleží na rozsahu. Pošlete pár vět o firmě a dostanete nabídku s pevnou cenou. Co cenu ovlivňuje, je v článku <a href=\"/blog/co-ovlivnuje-cenu-webu\">Co ovlivňuje cenu webu</a>."),
    ]
    desc = "Tvorba webových stránek v Karlových Varech a okolí. Weby na míru pro firmy, řemeslníky a školy ze Sokolova, Chebu, Ostrova a celého Karlovarského kraje."
    body = (block("Webdesignér a vývojář z Karlových Varů", "<p>Jsem z Karlových Varů a weby dělám sám: navrhnu je, naprogramuju a spustím na vaší doméně. Nejste u agentury, kde zakázku předává obchodník grafikovi a ten programátorovi. Celou dobu mluvíte se mnou.</p><p>S firmami z Varů a okolí se můžu sejít osobně. Podívám se, co děláte, a web pak nevypadá jako šablona, ale jako vaše firma.</p>")
            + block("Pro koho weby dělám", "<ul><li><strong>Řemeslníci a servisy.</strong> Web, který vede k telefonátu. Víc na stránce <a href=\"/web-pro-remeslniky\">Web pro řemeslníky</a>.</li><li><strong>Firmy a živnostníci.</strong> Prezentace služeb, reference a poptávka. Víc na stránce <a href=\"/tvorba-webu\">Tvorba webových stránek na míru</a>.</li><li><strong>Školy, školky a spolky.</strong> Web s administrací, kterou zvládne každý. Víc na stránce <a href=\"/web-pro-skoly-a-skolky\">Web pro školy a školky</a>.</li><li><strong>Firmy se starým webem.</strong> Přechod z WordPressu nebo Webnode. Víc na stránce <a href=\"/redesign-webu\">Redesign webu</a>.</li></ul>")
            + block("Kde působím", "<p>Karlovy Vary, <a href=\"/reference/ms-vrchlickeho\">Sokolov</a>, Cheb, Ostrov, Chodov, Nejdek, Mariánské Lázně, Františkovy Lázně, Aš a další města Karlovarského kraje. A na dálku pro firmy z celé republiky.</p>")
            + block("Aby vás v kraji našli", "<p>Místní zákazník hledá „instalatér Sokolov“ nebo „kadeřnictví Karlovy Vary“. Aby našel vás, musí web vyhledávačům jasně říct, co děláte a kde. U každého webu proto řeším:</p><ul><li>obor a města, kde působíte, v textu i ve strukturovaných datech,</li><li>přihlášení webu do Google Search Console a Seznam Webmaster,</li><li>rychlé načítání na mobilu,</li><li>firemní profil na Googlu a zápis na Firmy.cz, se kterými poradím.</li></ul>")
            + block("Ukázka z regionu", "<p>Mateřská škola Sokolov, Vrchlického 80 přešla z Webnode na vlastní web. Rodiče na něm hned najdou jídelníček, akce a zápis a školka si obsah spravuje sama. <a href=\"/reference/ms-vrchlickeho\">Celá reference</a></p>" + ref_cards(["ms-vrchlickeho", "extreme-line", "plynoservis-wilkes"]) + '<p style="margin-top:28px"><a class="ul" href="/reference/">Všechny reference</a></p>')
            + block("Časté otázky", faq_html(faq), ""))
    local_schema = service_schema(path, "Tvorba webových stránek Karlovy Vary", desc, "Tvorba webových stránek")
    local_schema["areaServed"] = [{"@type": "City", "name": c} for c in
                                  ["Karlovy Vary", "Sokolov", "Cheb", "Ostrov", "Chodov", "Nejdek", "Mariánské Lázně", "Františkovy Lázně", "Aš"]] \
        + [{"@type": "AdministrativeArea", "name": "Karlovarský kraj"}]
    schema = [local_schema, faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Tvorba webových stránek Karlovy Vary a okolí | Tadeáš Ujváry", desc=desc,
                           h1="Tvorba webových stránek v Karlových Varech",
                           lede="Weby na míru pro firmy, řemeslníky a školy z Karlových Varů, Sokolova, Chebu a celého kraje. Navrhnu, naprogramuju a spustím. A když chcete, sejdeme se osobně.",
                           crumbs=[("Tvorba webových stránek Karlovy Vary", path)], body=body, schema=schema, nav="/tvorba-webu")))
    return [(p, doc, UPDATED[p]) for p, doc in out]

# ---------------------------------------------------------------- blog

ARTICLES = {
    "web-na-miru-nebo-wordpress": {
        "nav": "Web na míru, nebo WordPress?", "date": "2026-12-10", "updated": "2026-12-14",
        "title": "Web na míru, nebo WordPress? Co se hodí pro firmu",
        "desc": "Srovnání webu na míru a WordPressu pro firemní web: rychlost, údržba, bezpečnost, cena a úpravy. Kdy se hodí jedno a kdy druhé.",
        "lede": "WordPress pohání velkou část internetu, ale pro malý firemní web často není nejlepší volba. Kdy se hodí a kdy ne.",
        "body": [
            ("Kdy je WordPress dobrá volba", "<p>WordPress je skvělý, když píšete hodně článků, na webu pracuje několik redaktorů nebo potřebujete funkci, kterou řeší hotový plugin. Najdete k němu spoustu šablon a vývojářů, takže nejste závislí na jednom člověku.</p>"),
            ("Kde WordPress zlobí", "<ul><li><strong>Aktualizace.</strong> Jádro, šablona i pluginy se musí pravidelně aktualizovat. Když se to zanedbá, web je zranitelný. Když se to udělá, občas se něco rozbije.</li><li><strong>Rychlost.</strong> Šablony a pluginy načítají kód, který váš web vůbec nepotřebuje. Na mobilu je to znát.</li><li><strong>Šablona.</strong> Web vypadá jako tisíce jiných a úpravy mimo možnosti šablony bývají pracné.</li><li><strong>Administrace.</strong> Pro člověka, který chce jen změnit otevírací dobu, je zbytečně složitá.</li></ul>"),
            ("Co nabízí web na míru", "<ul><li>Obsahuje jen to, co opravdu potřebujete, takže je rychlý.</li><li>Žádné pluginy k aktualizaci a méně míst, kudy se dá web napadnout.</li><li>Vzhled vychází z vaší firmy, ne ze šablony.</li><li>Administraci dostanete jen na to, co se mění: aktuality, jídelníček, nabídku zboží.</li></ul>"),
            ("Na co si dát pozor", "<p>U webu na míru jdou větší změny struktury přes vývojáře. Než si ho necháte udělat, zeptejte se, kde web poběží, kdo má přístup k doméně a co se stane, když budete chtít přejít k někomu jinému. Doména by měla být vždycky vaše.</p>"),
            ("Jak se rozhodnout", "<p>Pokud máte firmu, která potřebuje přehledně ukázat, co dělá, a přivést poptávky, web na míru vám ušetří starosti s údržbou a bude rychlejší. Pokud budete denně publikovat články s více autory, WordPress dává smysl.</p><p>Nevíte? Napište mi, co má web dělat, a řeknu vám upřímně, co se hodí víc. Víc o tom, jak weby stavím, je na stránce <a href=\"/tvorba-webu\">Tvorba webových stránek na míru</a>.</p>"),
        ],
    },
    "co-ma-mit-web-remeslnika": {
        "nav": "Co má mít web řemeslníka", "date": "2026-12-10", "updated": "2026-12-14",
        "title": "Co má mít web řemeslníka: 10 věcí, které přinášejí zakázky",
        "desc": "Kontrolní seznam pro web řemeslníka nebo servisní firmy: telefon, obor, oblast, fotky, služby, recenze a vyhledávače. Co přináší telefonáty a co ne.",
        "lede": "Člověk, který hledá instalatéra, elektrikáře nebo servis kotle, se na webu rozhoduje během pár vteřin. Tohle je deset věcí, které rozhodují, jestli zavolá vám.",
        "body": [
            ("1. Telefon hned nahoře", "<p>Číslo patří do hlavičky a na mobilu má být tlačítko, které rovnou vytáčí. Nikdo nechce hledat kontakt v patičce.</p>"),
            ("2. Obor v první větě", "<p>Ne „Jsme tu pro vás od roku…“, ale „Servis a opravy plynových kotlů“. Návštěvník musí hned vědět, že jste správně.</p>"),
            ("3. Oblast působnosti", "<p>Napište města a okresy, kam jezdíte. Zákazníkovi to ušetří telefonát a vyhledávačům to řekne, komu vás ukázat.</p>"),
            ("4. Reálné fotky", "<p>Fotky z vaší práce, i z telefonu, prodávají víc než usměvavý řemeslník z fotobanky. Zákazník chce vidět, jak pracujete vy.</p>"),
            ("5. Služby v bodech", "<p>Krátký seznam toho, co děláte. Dlouhé odstavce nikdo nečte.</p>"),
            ("6. Značky a certifikace, jen když jsou pravda", "<p>Autorizovaný servis konkrétních značek nebo certifikát je silný argument. Ale jen ověřený. Vymyšlené roky praxe se dřív nebo později provalí.</p>"),
            ("7. Recenze", "<p>Pár vět od skutečných zákazníků s jejich jménem nebo firmou. Odkažte i na recenze na Googlu.</p>"),
            ("8. Rychlost na mobilu", "<p>Většina lidí hledá řemeslníka z telefonu, často venku nebo v práci. Web, který se načítá pět vteřin, zavřou.</p>"),
            ("9. Jednoduchý kontakt", "<p>Telefon, e-mail a krátký formulář: jméno, telefon, co se děje. Každé pole navíc znamená méně poptávek.</p>"),
            ("10. Firemní profil na Googlu a Firmy.cz", "<p>Ve výsledcích s mapou rozhoduje hlavně firemní profil na Googlu a v Česku i Firmy.cz od Seznamu. Vyplňte je celé, přidejte fotky a odkaz na web.</p>"),
            ("Jak to vypadá v praxi", "<p>Takhle jsem postavil web pro <a href=\"/reference/plynoservis-wilkes\">Plynoservis Wilkes</a>: telefon je na stránce pětkrát, značky hned v úvodu a oblast napsaná jasně. Víc na stránce <a href=\"/web-pro-remeslniky\">Web pro řemeslníky</a>.</p>"),
        ],
    },
    "co-ovlivnuje-cenu-webu": {
        "nav": "Co ovlivňuje cenu webu", "date": "2026-12-10", "updated": "2026-12-14",
        "title": "Co ovlivňuje cenu webu na míru",
        "desc": "Na čem závisí cena firemního webu: počet stránek, texty a fotky, administrace, jazyky, napojení na další systémy a provoz. Jak získat přesnou nabídku.",
        "lede": "„Kolik stojí web?“ je jako „kolik stojí auto?“. Tady je, co cenu webu opravdu ovlivňuje, ať víte, na co se ptát.",
        "body": [
            ("Rozsah a struktura", "<p>Jednostránková vizitka je jiná práce než web s deseti podstránkami. Víc než počet stránek ale rozhoduje, kolik různých typů stránek web má. Deset referencí ve stejném formátu je méně práce než deset úplně odlišných stránek.</p>"),
            ("Texty a fotky", "<p>Když máte texty a fotky připravené, práce je rychlejší. Když je potřeba texty napsat, převzít ze starého webu nebo upravit fotky, je to práce navíc. Vyplatí se ji ale udělat pořádně, protože obsah prodává víc než design.</p>"),
            ("Administrace", "<p>Chcete si sami přidávat aktuality, jídelníček nebo zboží? Administrace se platí jednou, ale ušetří vám volání vývojáři při každé změně. Na web, kde se nic nemění, ji nepotřebujete.</p>"),
            ("Jazyky", "<p>Každý další jazyk znamená překlad, kontrolu a přepínání. U webů ve dvou nebo čtyřech jazycích je to znát.</p>"),
            ("Napojení na další systémy", "<p>Rezervace, platby, CRM, e-mailový marketing nebo automatizace poptávek. Každé napojení je samostatný kus práce.</p>"),
            ("Provoz po spuštění", "<p>Kromě samotného webu počítejte s doménou, případně hostingem a s úpravami v budoucnu. Statický web na moderní platformě bývá v provozu výrazně levnější než WordPress s placenými pluginy.</p>"),
            ("Tři typické rozsahy", "<p>Ceny tu neuvádím, protože každá zakázka je jinak velká. Pro představu tři rozsahy z mých referencí:</p><ul><li><strong>Jednostránkový web.</strong> Všechno podstatné na jedné stránce: co firma dělá, kde působí a jak jí zavolat. Takový web má <a href=\"/reference/plynoservis-wilkes\">Plynoservis Wilkes</a>.</li><li><strong>Web s administrací.</strong> Víc stránek a administrace, ve které si obsah upravujete sami. <a href=\"/reference/ms-vrchlickeho\">MŠ Vrchlického</a> má 11 stránek a sama si mění jídelníček, akce, aktuality i dokumenty.</li><li><strong>Vícejazyčný web.</strong> Každý jazyk znamená překlad a kontrolu navíc. <a href=\"/reference/oblaca\">Oblaca</a> má web ve čtyřech jazycích a vlastní administraci zboží.</li></ul><p>Čím víc stránek, jazyků a napojení, tím víc práce. Přesnou cenu pro váš web najdete v nabídce.</p>"),
            ("Jak probíhá platba", "<p>Cenu znáte předem z nabídky. Na začátku můžu chtít zálohu, zpravidla nejvýš polovinu ceny. Zbytek zaplatíte po předání webu. Faktury mají zpravidla splatnost 14 dní. V ceně jsou zpravidla dvě kola připomínek, rozsáhlé změny zadání nad rámec nabídky se počítají jako vícepráce. Podrobně to popisují <a href=\"/obchodni-podminky\">obchodní podmínky</a>.</p>"),
            ("Jak získat přesnou cenu", "<p>Pošlete mi pár vět: co firma dělá, co má web umět, jestli máte texty a fotky a jestli potřebujete administraci. Do nabídky napíšu pevnou cenu a co přesně za ni dostanete. Nezávazně.</p><p>Jak weby stavím, najdete na stránce <a href=\"/tvorba-webu\">Tvorba webových stránek na míru</a>.</p>"),
        ],
        "faq": [
            ("Proč na webu nemáte ceník?", "Každý web je jinak velký. Pošlete pár vět o firmě a o tom, co má web umět, a dostanete nabídku s pevnou cenou. Nezávazně."),
            ("Jak se platí?", "Bankovním převodem na fakturu se splatností 14 dní. Na začátku můžu chtít zálohu, zpravidla nejvýš polovinu ceny. Zbytek zaplatíte po předání webu."),
            ("Připočítáváte DPH?", "Ne. Nejsem plátce DPH, takže se k ceně z nabídky DPH nepřičítá."),
            ("Kolik kol připomínek je v ceně?", "Zpravidla dvě. Rozsáhlé změny zadání nad rámec nabídky se počítají jako vícepráce."),
            ("Co když budu chtít něco navíc?", "Rozsah se dá po dohodě změnit i po odsouhlasení nabídky. Může se tím ale změnit cena i termín dodání."),
        ],
    },
    "jak-dostat-web-do-googlu-a-seznamu": {
        "nav": "Jak dostat web do Googlu a na Seznam", "date": "2026-12-12", "updated": "2026-12-14",
        "title": "Jak dostat nový web do Googlu a na Seznam",
        "desc": "Nový web se ve vyhledávačích neobjeví sám. Postup krok za krokem: Google Search Console, Seznam Webmaster, sitemap, IndexNow, firemní profil a Firmy.cz.",
        "lede": "Spustili jste web a ve vyhledávání není? To je normální. Vyhledávače o něm zatím nevědí. Tady je postup, jak jim to říct.",
        "body": [
            ("Proč se nový web neobjeví hned", "<p>Google i Seznam web najdou až ve chvíli, kdy na něj narazí jejich robot. Na novou doménu nevede žádný odkaz, takže robot nemá kudy přijít. Čekat můžete týdny. Nebo jim o webu řeknete sami, což zabere půl hodiny.</p>"),
            ("1. Google Search Console", "<p>Search Console je bezplatný nástroj Googlu pro majitele webů. Přidáte v něm svou doménu a ověříte, že je vaše, nejčastěji záznamem u registrátora domény nebo souborem nahraným na web.</p><p>Pak odešlete mapu webu (sitemap) a u hlavních stránek požádáte o indexování přes Kontrolu adresy URL. Google stránky obvykle projde během několika dní.</p>"),
            ("2. Seznam Webmaster", "<p>V Česku hledá část lidí pořád na Seznamu, u starších zákazníků a u místních služeb to bývá hodně znát. Seznam má vlastní nástroj Seznam Webmaster. Postup je stejný: přidat web, ověřit vlastnictví a odeslat sitemapu.</p>"),
            ("3. Sitemap a robots.txt", "<p>Sitemap je seznam všech stránek webu ve formátu, kterému vyhledávače rozumí. Soubor robots.txt jim říká, kam smí a kde sitemapu najdou. Oba soubory mají být na webu od prvního dne.</p><p>Častá chyba po spuštění: na webu zůstane zákaz indexování z doby, kdy se web teprve stavěl. Vyhledávače ho pak poslušně ignorují.</p>"),
            ("4. IndexNow", "<p>IndexNow je způsob, jak vyhledávači poslat zprávu „tahle stránka je nová nebo se změnila“. Podporuje ho Seznam i Bing. Google ho nepoužívá, tam platí Search Console. U webů, kde se obsah mění, se vyplatí IndexNow zapojit, změny se pak ve výsledcích objeví rychleji.</p>"),
            ("5. Firemní profil na Googlu a Firmy.cz", "<p>U místních firem přichází velká část zákazníků z map, ne z klasických výsledků. Založte si firemní profil na Googlu a zápis na Firmy.cz, vyplňte je celé a přidejte odkaz na web. Je to zdarma a vyhledávače díky tomu vědí, že web patří skutečné firmě na konkrétní adrese.</p>"),
            ("6. Odkazy odjinud", "<p>Každý odkaz z jiného webu je pro vyhledávač cesta k vám i doporučení. Začněte tím, co je po ruce: profil na sociálních sítích, oborové katalogy, web dodavatele nebo partnera, stránka obce se seznamem místních firem.</p>"),
            ("Jak dlouho to trvá", "<p>První stránky se v Googlu obvykle objeví během několika dní, na Seznamu to bývá o něco déle. Dobré pozice na obecná slova jako „instalatér“ ale přicházejí postupně, v řádu měsíců. Rychleji se web prosadí na konkrétní dotazy, třeba „servis plynových kotlů Poděbrady“. Proto má být na webu jasně napsaný obor a oblast.</p>"),
            ("Jak to dělám já", "<p>Každý web, který spouštím, přihlásím do Google Search Console a Seznam Webmaster, odešlu sitemapu a zkontroluju, že se stránky indexují. Víc na stránce <a href=\"/tvorba-webu\">Tvorba webových stránek na míru</a>.</p>"),
        ],
    },
    "stavebnice-nebo-web-na-miru": {
        "nav": "Webnode, Wix, nebo web na míru?", "date": "2026-12-12", "updated": "2026-12-14",
        "title": "Webnode, Wix, nebo web na míru? Kdy stačí stavebnice",
        "desc": "Srovnání webových stavebnic jako Webnode nebo Wix s webem na míru: cena, rychlost, omezení a přenositelnost. Kdy stavebnice stačí a kdy už brzdí.",
        "lede": "Stavebnice slibují web za odpoledne a bez programátora. Někdy je to přesně to, co potřebujete. A někdy vás po roce začne brzdit.",
        "body": [
            ("Kdy stavebnice stačí", "<p>Začínáte, nemáte rozpočet a potřebujete hlavně někam napsat kontakt a otevírací dobu. Stavebnice jako Webnode nebo Wix vám dá web rychle a levně a nic se na něm nerozbije. Na první rok podnikání je to rozumná volba.</p>"),
            ("Kde stavebnice naráží", "<ul><li><strong>Platíte pořád.</strong> Vlastní doména a web bez reklamy bývají jen v placeném tarifu. Za pár let zaplatíte podobně jako za web na míru.</li><li><strong>Vzhled ze šablony.</strong> Stejnou šablonu používají stovky dalších webů. Úpravy mimo šablonu jsou těžké nebo nejdou vůbec.</li><li><strong>Rychlost.</strong> Stavebnice načítá kód pro všechny funkce, i ty, které nepoužíváte. Na mobilu je to znát.</li><li><strong>Web nejde odnést.</strong> Hotový web obvykle nevyexportujete a nepřenesete jinam. Když chcete odejít, začínáte znovu.</li><li><strong>Struktura podle stavebnice, ne podle vás.</strong> Jídelníček, katalog nebo vlastní administrace se do šablony často nevejdou.</li></ul>"),
            ("Co je jinak u webu na míru", "<ul><li>Platíte za vytvoření, provoz bývá levný.</li><li>Vzhled i struktura vycházejí z toho, co vaši zákazníci na webu hledají.</li><li>Web obsahuje jen to, co potřebuje, takže je rychlý.</li><li>Kód i doména jsou vaše. Web jde přenést k jinému dodavateli.</li></ul><p>Nevýhoda je vyšší cena na začátku a to, že větší změny struktury dělá vývojář.</p>"),
            ("Příklad z praxe", "<p>Mateřská škola Sokolov, Vrchlického 80 měla web na Webnode. Informace na něm byly, ale rodiče je hledali dlouho. Nový web má úvodní rozcestník na jídelníček, akce a zápis a školka si v administraci sama mění jídelníček, aktuality i dokumenty. Obsah ze starého webu se přenesl celý. <a href=\"/reference/ms-vrchlickeho\">Celá reference</a></p>"),
            ("Jak poznat, že jste ze stavebnice vyrostli", "<ul><li>Web se na mobilu načítá dlouho.</li><li>Chcete něco změnit a stavebnice to neumí.</li><li>Zákazníci volají s otázkami, na které má odpovídat web.</li><li>Stydíte se web poslat větší firmě nebo úřadu.</li><li>Platíte tarif a pořád narážíte na limity.</li></ul>"),
            ("Jak přejít", "<p>Přechod neznamená začít od nuly. Texty, fotky a dokumenty se převezmou, staré adresy se přesměrují na nové a doména zůstane stejná. Starý web běží, dokud nový není hotový. Jak to probíhá, popisuju na stránce <a href=\"/redesign-webu\">Redesign webu</a>.</p>"),
        ],
    },
    "co-pripravit-pred-tvorbou-webu": {
        "nav": "Co si připravit před tvorbou webu", "date": "2026-12-12", "updated": "2026-12-14",
        "title": "Co si připravit, než si objednáte web",
        "desc": "Kontrolní seznam podkladů pro nový web: cíl webu, texty, fotky, logo, doména a přístupy. Co mít připravené, aby web vznikl rychleji a levněji.",
        "lede": "Web vzniká rychleji a vyjde levněji, když má dodavatel od začátku dobré podklady. Tohle si připravte. A když něco nemáte, nevadí, jen je dobré to vědět předem.",
        "body": [
            ("1. Co má web dělat", "<p>Jedna věta stačí: „Chci, aby mi lidé z okolí volali kvůli opravě kotle.“ Nebo: „Chci, aby si pořadatel akce vybral atrakci a poslal poptávku.“ Podle toho se rozhoduje všechno ostatní, od struktury po to, co bude na první obrazovce.</p>"),
            ("2. Kdo jsou vaši zákazníci", "<p>Jiný web potřebuje firma, která prodává firmám, a jiný řemeslník, kterému volají lidé z ulice. Napište, kdo k vám chodí, odkud je a na co se nejčastěji ptá. Z těch otázek často vznikne polovina obsahu.</p>"),
            ("3. Texty", "<p>Nemusíte psát hotové texty. Stačí body: co děláte, pro koho, kde, čím se lišíte. Hodí se i ceník nebo aspoň orientační ceny, pokud je chcete zveřejnit. Texty z bodů napíše nebo učeše ten, kdo web dělá.</p>"),
            ("4. Fotky", "<p>Nejlépe fungují skutečné fotky: vaše práce, provozovna, lidé, auto s logem. Stačí z telefonu, když jsou ostré a je na nich vidět, co děláte. Fotobanka je až poslední možnost, zákazník ji pozná.</p>"),
            ("5. Logo a barvy", "<p>Pokud máte logo, pošlete ho v co nejlepší kvalitě, ideálně jako vektorový soubor (SVG, PDF nebo AI). Pokud logo nemáte, web se dá postavit i na dobře zvoleném písmu a názvu firmy.</p>"),
            ("6. Doména a přístupy", "<p>Zjistěte, jestli máte doménu, u koho je registrovaná a na koho je napsaná. Pokud máte starý web, budou potřeba přístupy k němu a k doméně. Víc v článku <a href=\"/blog/domena-a-hosting\">Doména a hosting: co si pohlídat</a>.</p>"),
            ("7. Weby, které se vám líbí", "<p>Dva nebo tři odkazy na weby, které se vám líbí, a pár slov proč. Klidně z jiného oboru. Dodavateli to řekne víc než dlouhý popis.</p>"),
            ("8. Kdo bude web měnit", "<p>Budou na webu aktuality, akce nebo nabídka, která se mění? Pak se vyplatí administrace. Pokud se web změní jednou za rok, je levnější napsat dodavateli.</p>"),
            ("Když nic z toho nemáte", "<p>Stačí napsat pár vět o firmě. Zbytek se dá projít po telefonu a podklady doplnit postupně. Co všechno ovlivní cenu, je v článku <a href=\"/blog/co-ovlivnuje-cenu-webu\">Co ovlivňuje cenu webu</a>.</p>"),
        ],
    },
    "domena-a-hosting": {
        "nav": "Doména a hosting: co si pohlídat", "date": "2026-12-12", "updated": "2026-12-14",
        "title": "Doména a hosting: co si pohlídat, aby web patřil vám",
        "desc": "Rozdíl mezi doménou a hostingem, na koho má být doména napsaná, jaké přístupy chtít od dodavatele a jak nepřijít o web ani o e-maily.",
        "lede": "Firmy nejčastěji nepřijdou o web kvůli hackerům, ale kvůli tomu, že doména je napsaná na někoho jiného. Co si pohlídat hned na začátku.",
        "body": [
            ("Doména a hosting nejsou totéž", "<p><strong>Doména</strong> je adresa, třeba vasefirma.cz. Platí se ročně a je to to nejcennější, co na internetu máte. <strong>Hosting</strong> je místo, kde jsou uložené soubory webu. Web se dá přestěhovat na jiný hosting během chvíle. Doménu, kterou vám někdo nevydá, nahradit nejde.</p>"),
            ("Doména má být napsaná na vás", "<p>U domén .cz vede registr sdružení CZ.NIC a u každé domény je uvedený držitel. Držitelem máte být vy nebo vaše firma, ne agentura, známý ani bývalý správce webu. Ověříte to ve veřejném vyhledávání na webu nic.cz.</p><p>Pokud je doména napsaná na někoho jiného, požádejte o převod, dokud jsou vztahy dobré. Je to běžná věc a zabere pár minut.</p>"),
            ("Přístupy, které máte mít", "<ul><li>Účet u registrátora, kde je doména vedená.</li><li>Přístup k nastavení DNS, tedy k tomu, kam doména míří.</li><li>Přístup k hostingu nebo platformě, kde web běží.</li><li>Zdrojové soubory webu, pokud jste si je zaplatili.</li><li>Přístupy k e-mailovým schránkám na doméně.</li></ul><p>Hesla si uložte na jedno bezpečné místo. Až budete chtít změnit dodavatele, ušetří to týdny.</p>"),
            ("E-maily na doméně", "<p>Adresa jmeno@vasefirma.cz působí lépe než bezplatná schránka. E-maily ale bývají navázané na doménu a někdy i na hosting. Při stěhování webu se proto vždy ptejte, co se stane s poštou. Správně udělané stěhování se e-mailů nedotkne.</p>"),
            ("Hlídejte si platnost", "<p>Doména se platí předem na rok nebo déle. Když platba propadne, web i e-maily přestanou fungovat a po čase si doménu může zaregistrovat někdo jiný. Zapněte si automatické prodlužování a upozornění posílejte na e-mail, který opravdu čtete.</p>"),
            ("Na co se zeptat dodavatele", "<ul><li>Na koho bude doména napsaná?</li><li>Kde web poběží a kolik stojí provoz ročně?</li><li>Dostanu přístupy a zdrojové soubory?</li><li>Co se stane, když budu chtít odejít jinam?</li></ul><p>Dobrý dodavatel na to odpoví bez vytáček.</p>"),
            ("Jak to dělám já", "<p>Web spouštím na doméně klienta a doména zůstává jeho. Když se web stěhuje, hlídám i e-maily a formuláře. Firmě ATP HEAT jsem takhle přestěhoval web na nový hosting a upravil formulář, aby poptávky chodily dál. Víc na stránce <a href=\"/redesign-webu\">Redesign webu</a>.</p>"),
        ],
    },
    "rychlost-webu": {
        "nav": "Rychlost webu: jak ji změřit", "date": "2026-12-12", "updated": "2026-12-14",
        "title": "Rychlost webu: proč na ní záleží a jak ji změřit",
        "desc": "Pomalý web stojí zákazníky i pozice ve vyhledávání. Jak rychlost změřit zdarma v PageSpeed Insights, co znamenají LCP, INP a CLS a co web nejčastěji zpomaluje.",
        "lede": "Když se web načítá dlouho, lidé odejdou dřív, než uvidí, co nabízíte. Rychlost si přitom každý změří sám a zdarma.",
        "body": [
            ("Proč na rychlosti záleží", "<p>Většina lidí dnes otevírá weby z telefonu, často na mobilních datech. Každá vteřina čekání navíc znamená, že část z nich klikne zpět a zkusí konkurenci. Rychlost navíc Google používá jako jeden ze signálů při řazení výsledků.</p>"),
            ("Jak rychlost změřit", "<p>Otevřete nástroj PageSpeed Insights od Googlu (pagespeed.web.dev), vložte adresu webu a spusťte test. Dívejte se hlavně na záložku pro mobil. Výsledkem je skóre od 0 do 100 a několik konkrétních čísel.</p><p>Skóre nad 90 je výborné, mezi 50 a 89 je co zlepšovat, pod 50 je web pomalý.</p>"),
            ("Co znamenají ty zkratky", "<ul><li><strong>LCP</strong> říká, za jak dlouho se zobrazí největší prvek stránky, obvykle hlavní fotka nebo nadpis. Dobrá hodnota je do 2,5 vteřiny.</li><li><strong>INP</strong> měří, jak rychle web reaguje na klepnutí. Dobrá hodnota je do 200 milisekund.</li><li><strong>CLS</strong> hlídá, jestli obsah při načítání neposkakuje. Znáte to: chcete klepnout na tlačítko a to uskočí. Dobrá hodnota je do 0,1.</li></ul>"),
            ("Co web nejčastěji zpomaluje", "<ul><li><strong>Velké fotky.</strong> Fotka přímo z foťáku má několik megabajtů. Na web stačí zlomek.</li><li><strong>Pluginy a šablony.</strong> Každý plugin přidává kód, který se načítá na každé stránce, i když ho nepotřebuje.</li><li><strong>Cizí skripty.</strong> Chatovací okna, sledovací kódy, vložené mapy a videa.</li><li><strong>Písma.</strong> Pět řezů písma načítaných z cizího serveru.</li><li><strong>Levný hosting.</strong> Server, který odpovídá pomalu, nezachrání ani dobře napsaný web.</li></ul>"),
            ("Co s tím jde udělat", "<p>Fotky zmenšit a uložit v úsporném formátu. Odstranit pluginy a skripty, které nikdo nepoužívá. Videa a mapy načítat až ve chvíli, kdy k nim návštěvník dojde. U starého webu na těžké šabloně ale úpravy pomůžou jen částečně a rychlejší cesta bývá postavit web znovu a čistě.</p>"),
            ("Jak to dělám já", "<p>Weby píšu od nuly, takže obsahují jen kód, který opravdu potřebují. Fotky zmenšuju pro mobil a písma ukládám přímo na web. Proč nepoužívám WordPress, vysvětluju v článku <a href=\"/blog/web-na-miru-nebo-wordpress\">Web na míru, nebo WordPress?</a></p>"),
        ],
    },
}


def cz_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)}. {int(m)}. {y}"


ABOUT_AUTHOR = ("<p>Tadeáš Ujváry navrhuje a programuje weby na míru pro firmy z celé ČR. Sídlí v Karlových Varech "
                "a každý web dělá sám, od návrhu po spuštění. <a href=\"/o-mne\">Víc o autorovi</a></p>")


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
                      desc="Články o webech pro firmy a řemeslníky: cena webu, WordPress a stavebnice, doména a hosting, rychlost webu a jak dostat web do Googlu a na Seznam.",
                      h1="Blog o webech pro firmy", lede="Krátké články pro firmy, které řeší nový web. Bez žargonu.",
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
    body = (block("Co dělám", nb("<p>Weby na míru pro firmy, <a href=\"/web-pro-remeslniky\">řemeslníky</a> a <a href=\"/web-pro-skoly-a-skolky\">školy</a>, <a href=\"/redesign-webu\">redesigny</a> starých webů a <a href=\"/vicejazycny-web\">vícejazyčné weby</a>. K tomu <a href=\"/aplikace-na-miru\">webové aplikace</a> pro řemeslníky a malé firmy, <a href=\"/automatizace\">automatizace přes n8n a AI</a> a <a href=\"/produktove-fotky-a-videa\">produktové fotky a videa</a> pro e-shopy.</p>"))
            + block("Jak pracuju", nb("<ul><li><strong>Návrh dřív než kód.</strong> Nejdřív vyřešíme strukturu a vzhled, programovat začnu až potom.</li><li><strong>Bez šablon a bez WordPressu.</strong> Každý web píšu od nuly, takže obsahuje jen kód, který opravdu potřebuje.</li><li><strong>Mluvíte přímo se mnou.</strong> Web navrhuju, programuju i spouštím sám. Žádný obchodník ani předávání mezi lidmi.</li><li><strong>Jen ověřené údaje.</strong> Značky, certifikace a roky praxe dávám na web, jen když jsou ověřené.</li></ul><p>Pracuju většinou na dálku přes e-mail, telefon a videohovor. S firmami z Karlových Varů a okolí se rád sejdu osobně.</p>"))
            + block("Pro koho jsem pracoval", nb(f"<ul><li><strong>Weby:</strong> {refs}.</li><li><strong>Stěhování webu na nový hosting:</strong> ATP HEAT.</li><li><strong>Produktové fotky a videa:</strong> Dr. Jungle, Auto Stojčín, FRUWE, Jsemfit.cz a Vitestin (NATURA IMUNECO).</li><li><strong>Další klienti:</strong> Ordinace-čekárny.cz, Autodílos a PH Professional.</li></ul><p><a href=\"/reference/\">Všechny reference</a> se zadáním a řešením.</p>"))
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
                      desc="Tadeáš Ujváry, vývojář a designér z Karlových Varů. Jak pracuju, pro koho jsem dělal, "
                           "technologie a fakturační údaje.",
                      lede="Jsem Tadeáš Ujváry. Navrhuju a programuju weby na míru pro firmy z celé republiky. Sídlím v Karlových Varech a na každém webu pracuju sám, od návrhu po spuštění.",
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
