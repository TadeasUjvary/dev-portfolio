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
TODAY = "2026-12-10"
BEACON = 'ae2425b2f2ba46db842d1a4968dc9fb4'

ARROW = ('<svg class="arrow" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" '
         'aria-hidden="true"><path d="M4.5 11.5l7-7M5.5 4.5h6v6"/></svg>')

# ---------------------------------------------------------------- shared data

SERVICES = [
    ("/tvorba-webu", "Tvorba webů na míru", "Firemní weby psané od nuly, bez šablon a bez WordPressu."),
    ("/web-pro-remeslniky", "Web pro řemeslníky", "Weby pro servisy a řemeslné firmy, které mají přinášet telefonáty."),
    ("/redesign-webu", "Redesign webu", "Nový web místo starého WordPressu nebo stavebnice."),
    ("/automatizace", "Automatizace a AI", "E-maily, tabulky, CRM a AI propojené přes n8n."),
    ("/produktove-fotky-a-videa", "Produktové fotky a videa", "Vizuály a videa pro e-shopy a sítě bez fotostudia."),
]

REVIEWS = {
    "drjungle": ("K Tadeášovi jsme se vrátili už třikrát. Fotky, videa i reklamy na sítě, pokaždé včas a bez dlouhého vysvětlování.",
                 "JungleMania s.r.o.", "e-shop Dr. Jungle", "drjungle.png"),
    "atp": ("Web nám přestěhoval na nový hosting a upravil formulář tak, že jsme o nic nepřišli. Na Tadeáše se dá spolehnout.",
            "ATP HEAT s.r.o.", "technické vysoušení", "atp.png"),
    "ms": ("Rodiče na novém webu najdou všechno důležité a aktuality si přidáváme samy. Přesně tohle nám chybělo.",
           "Mateřská škola Sokolov, Vrchlického 80", "", "ms-vrchlickeho.png"),
    "extremeline": ("Web ve dvou jazycích ukazuje přesně to, co děláme. Domluva byla rychlá a bez zbytečných schůzek.",
                    "Extreme Line s.r.o.", "výškové práce", "extremeline.png"),
    "stojcin": ("Z našich fotek bagříků udělal produktové snímky jako z ateliéru. Rychle a bez složitého focení.",
                "Auto Stojčín s.r.o.", "", "auto-stojcin.png"),
    "wilkes": ("Konečně máme web, za který se nemusíme stydět. Tadeáš vyřešil všechno od návrhu až po spuštění.",
               "Plynoservis Wilkes", "servis plynových kotlů", "wilkes.png"),
    "martines": ("Kreativy do kampaní dodal ve všech formátech pro Meta i Google. Spolupráce byla rychlá a přehledná.",
                 "Martines interiéry, s.r.o.", "Ordinace-čekárny.cz", "ordinace-cekarny.png"),
    "oblaca": ("Web ve čtyřech jazycích si přes administraci upravujeme sami. Hotový byl dřív, než jsme čekali.",
               "Oblaca s.r.o.", "mezinárodní obchod", None),
    "kolotoce": ("Pořadatelé teď mají všechny naše atrakce přehledně na jednom místě. Web sedí k tomu, co děláme.",
                 "Kolotoče Janeček", "pouťové atrakce", "kolotoce.png"),
    "fruwe": ("Videa a vizuály k našemu mraženému ovoci byly hotové rychle a vypadají profesionálně.",
              "FRUWE, s.r.o.", "", "fruwe.png"),
    "jsemfit": ("Šest videí na sítě přesně podle zadání. Žádné předělávání, rovnou šla ven.",
                "Jsemfit.cz", "", "jsemfit.png"),
    "natura": ("Produktové fotky a videa vypadají profesionálně a hodí se na web i na sítě.",
               "NATURA IMUNECO, s.r.o.", "Vitestin", "natura-imuneco.png"),
}

# ---------------------------------------------------------------- helpers

def nb(text):
    """Glue Czech one-letter prepositions to the next word (same as index.html)."""
    import re
    return re.sub(r"(?<![^\s(„>])([kKsSvVzZoOuUiIaA]) ", r"\1&nbsp;", text)


def review(key):
    text, who, what, logo = REVIEWS[key]
    img = (f'<img src="/assets/clients/{logo}" alt="" height="24" loading="lazy">' if logo else "")
    sub = f", {what}" if what else ""
    return (f'<figure class="quote"><blockquote><p>„{nb(text)}“</p></blockquote>'
            f'<figcaption>{img}<span><b>{who}</b>{sub}</span></figcaption></figure>')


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


def ref_cards(slugs):
    out = []
    for s in slugs:
        r = REFS[s]
        out.append(f'<a class="card" href="/reference/{s}"><div class="shot"><img src="/assets/{r["img"]}" '
                   f'width="1280" height="800" loading="lazy" alt="Náhled webu {r["name"]}"></div>'
                   f'<h3>{r["name"]}</h3><p>{nb(r["short"])}</p></a>')
    return '<div class="cards">' + "".join(out) + "</div>"


def page(*, path, title, desc, h1, lede, crumbs, body, schema, nav=None, meta="", og_type="website", hero_img=None):
    url = SITE + path
    crumb_items = [("Domů", "/")] + crumbs
    crumb_html = "".join(
        f'<li><a href="{u}">{t}</a></li>' if i < len(crumb_items) - 1 else f'<li aria-current="page">{t}</li>'
        for i, (t, u) in enumerate(crumb_items))
    graph = [
        {
            "@type": "WebPage", "@id": f"{url}#webpage", "url": url, "name": title, "description": desc,
            "inLanguage": "cs-CZ", "isPartOf": {"@id": f"{SITE}/#website"},
            "about": {"@id": f"{SITE}/#business"}, "breadcrumb": {"@id": f"{url}#breadcrumb"},
        },
        {
            "@type": "BreadcrumbList", "@id": f"{url}#breadcrumb",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t, "item": SITE + u}
                                for i, (t, u) in enumerate(crumb_items)],
        },
    ] + schema
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2)
    og_img = f"{SITE}/assets/{hero_img}" if hero_img else f"{SITE}/og.png"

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
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="Tadeáš Ujváry">
  <meta property="og:locale" content="cs_CZ">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{og_img}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#F4F3EE" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#121210" media="(prefers-color-scheme: dark)">
  <meta name="color-scheme" content="light dark">
  <link rel="icon" href="/favicon.ico?v=3" sizes="32x32">
  <link rel="icon" href="/favicon.svg?v=3" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png?v=3">
  <link rel="manifest" href="/site.webmanifest">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/assets/page.css?v=1">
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
    <header class="head wrap">
      <h1>{nb(h1)}</h1>
      <p class="lede">{nb(lede)}</p>{f'<p class="meta">{meta}</p>' if meta else ""}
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
      <div><h2>Tadeáš Ujváry</h2><ul><li><a href="/">Hlavní stránka</a></li><li><a href="/#o-mne">O mně</a></li><li><a href="/obchodni-podminky">Obchodní podmínky</a></li><li><a href="https://github.com/TadeasUjvary" rel="me noopener" target="_blank">GitHub</a></li></ul></div>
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
        "review": "kolotoce", "service": "/tvorba-webu",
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
        "review": "extremeline", "service": "/web-pro-remeslniky",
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
        "review": "ms", "service": "/redesign-webu",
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
        "review": "wilkes", "service": "/web-pro-remeslniky",
    },
    "oblaca": {
        "name": "Oblaca", "img": "work-oblaca.jpg", "url": "https://oblaca-navrh.mrakodrap.workers.dev",
        "short": "Čtyřjazyčný web s administrací pro obchodní firmu",
        "title": "Oblaca: čtyřjazyčný web s administrací zboží",
        "desc": "Reference: web pro obchodní společnost Oblaca s.r.o. ve čtyřech jazycích, s vlastní administrací nabídky a poptávky zboží.",
        "lede": "Oblaca nakupuje a prodává zboží po celém světě. Nabídka se pořád mění, takže firma potřebovala web, který si upraví sama, a to ve čtyřech jazycích.",
        "facts": [("Klient", "Oblaca s.r.o."), ("Obor", "Mezinárodní obchod"),
                  ("Jazyky webu", "Čeština, angličtina, němčina, polština"), ("Co jsem dělal", "Návrh, kód, administrace, spuštění")],
        "task": "<p>Zboží přichází a odchází po týdnech. Kdyby každou změnu musel dělat vývojář, web by byl pořád pozadu. Navíc obchodní partneři jsou z různých zemí.</p>",
        "solution": "<ul><li>Aktuální nabídka a aktuální poptávka jako přehledné karty se stavem, balením, původem a fotkami.</li><li>Detail každé položky s parametry a fotkami.</li><li>Vlastní administrace, ve které firma přidává, upravuje a maže zboží.</li><li>Čtyři jazyky s přepínačem vlajkami.</li><li>Bez košíku a registrace: zákazník rovnou napíše poptávku.</li></ul>",
        "review": "oblaca", "service": "/tvorba-webu",
    },
}


def build_reference(slug, r):
    path = f"/reference/{slug}"
    facts = "".join(f"<div><dt>{k}</dt><dd>{nb(v)}</dd></div>" for k, v in r["facts"])
    host = r["url"].split("//")[1].removeprefix("www.")
    facts += f'<div><dt>Web</dt><dd><a class="ul" href="{r["url"]}" target="_blank" rel="noopener">{host} ↗</a></dd></div>'
    others = [s for s in REFS if s != slug][:3]
    svc = next(s for s in SERVICES if s[0] == r["service"])
    body = (f'<div class="wrap hero-shot"><div class="shot"><img src="/assets/{r["img"]}" width="1280" height="800" '
            f'alt="Úvodní stránka webu {r["name"]}" fetchpriority="high"></div></div>'
            + block("Projekt", f'<dl class="facts">{facts}</dl>', "")
            + block("Zadání", nb(r["task"]))
            + block("Řešení", nb(r["solution"]))
            + block("Co říká klient", review(r["review"]), "")
            + block("Podobná služba", link_list([svc]), "")
            + block("Další reference", ref_cards(others), ""))
    schema = [{
        "@type": "CreativeWork", "@id": f"{SITE}{path}#work", "name": r["name"], "description": r["desc"],
        "url": r["url"], "image": f"{SITE}/assets/{r['img']}", "creator": {"@id": f"{SITE}/#person"},
        "review": {"@type": "Review", "reviewBody": REVIEWS[r["review"]][0],
                   "author": {"@type": "Organization", "name": REVIEWS[r["review"]][1]}},
    }]
    return path, page(path=path, title=f"{r['title']} | Tadeáš Ujváry", desc=r["desc"], h1=r["name"],
                      lede=r["lede"], crumbs=[("Reference", "/reference/"), (r["name"], path)],
                      body=body, schema=schema, nav="/reference/", hero_img=r["img"])


def build_reference_index():
    path = "/reference/"
    desc = "Weby, které jsem navrhl a naprogramoval pro klienty: řemeslníci, servisní firmy, mateřská škola i mezinárodní obchod. Zadání, řešení a co říká klient."
    body = (block("Weby pro klienty", ref_cards(list(REFS)), "")
            + block("Fotky, videa a kampaně",
                    "<p>Kromě webů dělám produktové fotky, videa a kreativy do kampaní. Pro koho a jak, je na stránce "
                    "<a href=\"/produktove-fotky-a-videa\">Produktové fotky a videa</a>.</p>"
                    + review("drjungle") + review("stojcin")))
    schema = [{"@type": "CollectionPage", "@id": f"{SITE}{path}#collection", "name": "Reference",
               "hasPart": [{"@id": f"{SITE}/reference/{s}#work"} for s in REFS]}]
    return path, page(path=path, title="Reference: weby pro firmy | Tadeáš Ujváry", desc=desc, h1="Reference",
                      lede="Weby, které jsem navrhl, naprogramoval a spustil pro klienty. U každého najdete zadání, řešení a co na to říká klient.",
                      crumbs=[("Reference", path)], body=body, schema=schema, nav="/reference/")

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
    desc = "Weby na míru pro firmy z celé ČR. Psané od nuly, bez šablon a bez WordPressu. Návrh, kód i spuštění dělá jeden člověk. Nezávazná nabídka e-mailem."
    body = (block("Co dostanete", "<ul><li><strong>Návrh dřív než kód.</strong> Nejdřív vyřešíme strukturu a vzhled, programovat se začne až potom.</li><li><strong>Rychlý web na mobilu i počítači.</strong> Žádné zbytečné pluginy ani těžké šablony.</li><li><strong>Základ pro vyhledávače.</strong> Titulky, popisy, strukturovaná data, sitemap a napojení na Google i Seznam.</li><li><strong>Administrace tam, kde ji potřebujete.</strong> Aktuality, jídelníček nebo nabídku zboží si upravíte sami.</li><li><strong>Víc jazyků.</strong> Dělal jsem weby ve dvou i čtyřech jazycích.</li><li><strong>Spuštění na vaší doméně</strong> s HTTPS a měřením návštěvnosti bez cookie lišty.</li></ul>")
            + block("Jak to probíhá", "<ol><li>Napíšete pár vět o firmě a o tom, co má web umět.</li><li>Pošlu návrh řešení a cenovou nabídku, nezávazně.</li><li>Navrhnu vzhled a strukturu a doladíme je spolu.</li><li>Web naprogramuju a ukážu vám ho na testovací adrese.</li><li>Spustím ho na vaší doméně a přihlásím do vyhledávačů.</li></ol><p>Celou dobu mluvíte se mnou, s tím, kdo na webu opravdu pracuje. Žádný obchodník ani předávání mezi lidmi.</p>")
            + block("Odkud jsou klienti", "<p>Sídlím v Karlových Varech, ale pracuju pro firmy z celé republiky. Kolotoče Janeček jezdí po celém Česku, Plynoservis Wilkes je z Poděbrad a Oblaca obchoduje po celém světě. Osobně se potkat nemusíme, stačí e-mail a telefon.</p>")
            + block("Reference", ref_cards(["kolotoce-janecek", "extreme-line", "oblaca"]) + '<p style="margin-top:28px"><a class="ul" href="/reference/">Všechny reference</a></p>', "")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Tvorba webů na míru", desc, "Tvorba webových stránek"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Tvorba webů na míru pro firmy z celé ČR | Tadeáš Ujváry", desc=desc,
                           h1="Tvorba webů na míru",
                           lede="Firemní weby psané od nuly, bez šablon a bez WordPressu. Navrhnu je, naprogramuju a spustím na vaší doméně. Pro firmy z celé republiky, většinou na dálku.",
                           crumbs=[("Tvorba webů na míru", path)], body=body, schema=schema, nav=path)))

    # 2. web pro remeslniky
    path = "/web-pro-remeslniky"
    faq = [
        ("Nemám dobré fotky, nevadí to?", "Stačí fotky z telefonu přímo z práce. Vyberu ty použitelné a upravím je. Reálná fotka vaší práce prodává líp než fotobanka."),
        ("Potřebuju vůbec web, když mám Facebook?", "Facebook ve vyhledávání skoro nenajdete a příspěvky rychle zapadnou. Web s jasným oborem a oblastí působnosti vás ukáže lidem, kteří zrovna hledají řemeslníka."),
        ("Dá se web najít v jiných městech, než kde sídlím?", "Ano, když je oblast působnosti napsaná na webu i ve strukturovaných datech a máte vyplněný firemní profil na Googlu a na Firmy.cz. S obojím pomůžu."),
    ]
    desc = "Web pro řemeslníky, servisy a stavební firmy. Telefon hned nahoře, jasný obor a oblast, reálné fotky práce. Weby pro řemeslníky z celé ČR."
    body = (block("Co web řemeslníka potřebuje", "<ul><li><strong>Telefon hned nahoře</strong> a na mobilu jako tlačítko, které rovnou vytočí číslo.</li><li><strong>Obor a oblast hned v úvodu.</strong> Návštěvník do pár vteřin pozná, jestli děláte to, co potřebuje, a jestli k němu přijedete.</li><li><strong>Reálné fotky práce</strong> místo fotobanky.</li><li><strong>Služby v bodech</strong>, bez dlouhých odstavců.</li><li><strong>Jen ověřené údaje.</strong> Značky, certifikace a roky praxe jen tehdy, když jsou pravda.</li><li><strong>Jednoduchý kontakt.</strong> Telefon, e-mail a krátký formulář bez zbytečných polí.</li></ul><p>Podrobný seznam je v článku <a href=\"/blog/co-ma-mit-web-remeslnika\">Co má mít web řemeslníka</a>.</p>")
            + block("Ukázky", "<h3>Plynoservis Wilkes</h3><p>Servis plynových kotlů v oblasti Poděbrady, Nymburk, Kolín a Praha. Telefon je na webu pětkrát, hned v úvodu jsou značky, pro které je servis autorizovaný. <a href=\"/reference/plynoservis-wilkes\">Celá reference</a></p><h3>Extreme Line</h3><p>Výškové práce lanovým přístupem, web česky i anglicky. Vysvětluje, proč je lano levnější než lešení, a vede k poptávce. <a href=\"/reference/extreme-line\">Celá reference</a></p><h3>Kolotoče Janeček</h3><p>Pouťové atrakce po celé ČR. Katalog atrakcí, fotky z akcí a poptávka na jednom místě. <a href=\"/reference/kolotoce-janecek\">Celá reference</a></p>" + review("wilkes"))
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
            + block("Příklad: z Webnode na vlastní web", "<p>Mateřská škola Sokolov, Vrchlického 80 měla web na Webnode. Nový web má 11 přehledných stránek a vlastní administraci, ve které si školka sama upravuje jídelníček, akce, aktuality a dokumenty. Všechen obsah ze starého webu se přenesl. <a href=\"/reference/ms-vrchlickeho\">Celá reference</a></p>" + review("ms"))
            + block("Příklad: stěhování webu", "<p>Někdy není potřeba nový vzhled, jen web dostat jinam. Firmě ATP HEAT jsem web přestěhoval na nový hosting a upravil formulář tak, aby poptávky chodily dál.</p>" + review("atp"))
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

    # 5. produktove fotky a videa
    path = "/produktove-fotky-a-videa"
    faq = [
        ("Co od vás potřebuju?", "Obyčejnou fotku produktu, klidně z telefonu na bílém pozadí. Z ní vznikne scéna nebo video."),
        ("Pro jaké sítě videa děláte?", "Pro Instagram, Facebook i TikTok a kreativy do reklam na Metě a Googlu ve všech potřebných formátech."),
        ("Je to AI?", "Ano, vizuály a videa vznikají pomocí AI z vašich skutečných produktových fotek. Produkt zůstává takový, jaký je, mění se scéna kolem něj."),
    ]
    desc = "Produktové fotky a videa pro e-shopy a sociální sítě bez fotostudia. Z jedné fotky produktu reklamní vizuál nebo video. Klienti z celé ČR."
    body = (block("Co dodávám", "<ul><li>Produktové fotky na web a do e-shopu.</li><li>Krátká videa na sociální sítě.</li><li>Kreativy do kampaní pro Meta i Google ve všech formátech.</li></ul><p>Z jedné obyčejné fotky produktu vznikne scéna, která by jinak znamenala pronájem ateliéru, fotografa a stylistu. Ukázky jsou na webu <a href=\"https://ujvary-studio.mrakodrap.workers.dev\" target=\"_blank\" rel=\"noopener\">Ujváry Studio</a>.</p>")
            + block("Co říkají klienti", review("drjungle") + review("stojcin") + review("fruwe") + review("jsemfit") + review("martines") + review("natura"), "")
            + block("Další služby", link_list([s for s in SERVICES if s[0] != path]), "")
            + block("Časté otázky", faq_html(faq), ""))
    schema = [service_schema(path, "Produktové fotky a videa", desc, "Produktová fotografie a video"), faq_schema(faq, SITE + path)]
    out.append((path, page(path=path, title="Produktové fotky a videa bez fotostudia | Tadeáš Ujváry", desc=desc,
                           h1="Produktové fotky a videa bez fotostudia",
                           lede="Z běžné fotky produktu udělám reklamní vizuál nebo krátké video na web a sítě. Bez ateliéru a bez focení.",
                           crumbs=[("Produktové fotky a videa", path)], body=body, schema=schema, nav="/tvorba-webu",
                           hero_img="work-aivideo.jpg")))
    return out

# ---------------------------------------------------------------- blog

ARTICLES = {
    "web-na-miru-nebo-wordpress": {
        "nav": "Web na míru, nebo WordPress?",
        "title": "Web na míru, nebo WordPress? Co se hodí pro firmu",
        "desc": "Srovnání webu na míru a WordPressu pro firemní web: rychlost, údržba, bezpečnost, cena a úpravy. Kdy se hodí jedno a kdy druhé.",
        "lede": "WordPress pohání velkou část internetu, ale pro malý firemní web často není nejlepší volba. Kdy se hodí a kdy ne.",
        "body": [
            ("Kdy je WordPress dobrá volba", "<p>WordPress je skvělý, když píšete hodně článků, na webu pracuje několik redaktorů nebo potřebujete funkci, kterou řeší hotový plugin. Najdete k němu spoustu šablon a vývojářů, takže nejste závislí na jednom člověku.</p>"),
            ("Kde WordPress zlobí", "<ul><li><strong>Aktualizace.</strong> Jádro, šablona i pluginy se musí pravidelně aktualizovat. Když se to zanedbá, web je zranitelný. Když se to udělá, občas se něco rozbije.</li><li><strong>Rychlost.</strong> Šablony a pluginy načítají kód, který váš web vůbec nepotřebuje. Na mobilu je to znát.</li><li><strong>Šablona.</strong> Web vypadá jako tisíce jiných a úpravy mimo možnosti šablony bývají pracné.</li><li><strong>Administrace.</strong> Pro člověka, který chce jen změnit otevírací dobu, je zbytečně složitá.</li></ul>"),
            ("Co nabízí web na míru", "<ul><li>Obsahuje jen to, co opravdu potřebujete, takže je rychlý.</li><li>Žádné pluginy k aktualizaci a méně míst, kudy se dá web napadnout.</li><li>Vzhled vychází z vaší firmy, ne z šablony.</li><li>Administraci dostanete jen na to, co se mění: aktuality, jídelníček, nabídku zboží.</li></ul>"),
            ("Na co si dát pozor", "<p>U webu na míru jdou větší změny struktury přes vývojáře. Než si ho necháte udělat, zeptejte se, kde web poběží, kdo má přístup k doméně a co se stane, když budete chtít přejít k někomu jinému. Doména by měla být vždycky vaše.</p>"),
            ("Jak se rozhodnout", "<p>Pokud máte firmu, která potřebuje přehledně ukázat, co dělá, a přivést poptávky, web na míru vám ušetří starosti s údržbou a bude rychlejší. Pokud budete denně publikovat články s více autory, WordPress dává smysl.</p><p>Nevíte? Napište mi, co má web dělat, a řeknu vám upřímně, co se hodí víc. Víc o tom, jak weby stavím, je na stránce <a href=\"/tvorba-webu\">Tvorba webů na míru</a>.</p>"),
        ],
    },
    "co-ma-mit-web-remeslnika": {
        "nav": "Co má mít web řemeslníka",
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
        "nav": "Co ovlivňuje cenu webu",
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
            ("Jak získat přesnou cenu", "<p>Pošlete mi pár vět: co firma dělá, co má web umět, jestli máte texty a fotky a jestli potřebujete administraci. Do nabídky napíšu pevnou cenu a co přesně za ni dostanete. Nezávazně.</p><p>Jak weby stavím, najdete na stránce <a href=\"/tvorba-webu\">Tvorba webů na míru</a>.</p>"),
        ],
    },
}


def build_article(slug, a):
    path = f"/blog/{slug}"
    body = "".join(block(h, nb(b)) for h, b in a["body"])
    others = [(f"/blog/{s}", o["nav"], o["lede"]) for s, o in ARTICLES.items() if s != slug]
    body += block("Další články", link_list(others), "")
    schema = [{
        "@type": "BlogPosting", "@id": f"{SITE}{path}#article", "headline": a["title"], "description": a["desc"],
        "url": SITE + path, "mainEntityOfPage": {"@id": f"{SITE}{path}#webpage"}, "inLanguage": "cs-CZ",
        "datePublished": TODAY, "dateModified": TODAY, "image": f"{SITE}/og.png",
        "author": {"@id": f"{SITE}/#person"}, "publisher": {"@id": f"{SITE}/#person"},
    }]
    return path, page(path=path, title=f"{a['title']} | Tadeáš Ujváry", desc=a["desc"], h1=a["title"],
                      lede=a["lede"], crumbs=[("Blog", "/blog/"), (a["nav"], path)], body=body, schema=schema,
                      nav="/blog/", meta="Tadeáš Ujváry · 10. 12. 2026", og_type="article")


def build_blog_index():
    path = "/blog/"
    items = [(f"/blog/{s}", a["title"], a["lede"]) for s, a in ARTICLES.items()]
    schema = [{"@type": "Blog", "@id": f"{SITE}{path}#blog", "name": "Blog Tadeáše Ujváryho", "inLanguage": "cs-CZ",
               "author": {"@id": f"{SITE}/#person"},
               "blogPost": [{"@id": f"{SITE}/blog/{s}#article"} for s in ARTICLES]}]
    return path, page(path=path, title="Blog o webech pro firmy | Tadeáš Ujváry",
                      desc="Články o tvorbě webů pro firmy a řemeslníky: WordPress nebo web na míru, co má mít web řemeslníka a co ovlivňuje cenu webu.",
                      h1="Blog", lede="Krátké články pro firmy, které řeší nový web. Bez žargonu.",
                      crumbs=[("Blog", path)], body=block("Články", link_list(items), ""), schema=schema, nav="/blog/")

# ---------------------------------------------------------------- main

def main():
    pages = build_services()
    pages += [build_reference(s, r) for s, r in REFS.items()] + [build_reference_index()]
    pages += [build_article(s, a) for s, a in ARTICLES.items()] + [build_blog_index()]
    for path, doc in pages:
        f = ROOT / path.lstrip("/") / "index.html" if path.endswith("/") else ROOT / (path.lstrip("/") + ".html")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(doc, encoding="utf-8")
        print("wrote", f.relative_to(ROOT))
    # sitemap: home + legal + generated pages
    urls = [("/", "1.0", "monthly"), ("/obchodni-podminky", "0.3", "yearly")]
    urls += [(p, "0.9" if p in [s[0] for s in SERVICES] else "0.7", "monthly") for p, _ in pages]
    rows = "\n".join(f"  <url>\n    <loc>{SITE}{p}</loc>\n    <lastmod>{TODAY if p != '/obchodni-podminky' else '2026-11-25'}</lastmod>\n"
                     f"    <changefreq>{c}</changefreq>\n    <priority>{pr}</priority>\n  </url>" for p, pr, c in urls)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n',
        encoding="utf-8")
    print("wrote sitemap.xml with", len(urls), "urls")


if __name__ == "__main__":
    main()
