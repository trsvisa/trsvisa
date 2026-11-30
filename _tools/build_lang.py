#!/usr/bin/env python3
"""Build separate English and Russian pages from the bilingual sources.

Edit pages in _src/ (they keep both languages side by side in
<... class="lang-en"> / <... class="lang-ru"> elements), then run:

    python3 _tools/build_lang.py

It writes the English pages to the site root (/about.html ...) and the
Russian pages to /ru/ (/ru/about.html ...), and regenerates sitemap.xml.
Folders starting with "_" are not published by GitHub Pages (Jekyll).
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "_src")
SITE = "https://trsvisa.co.uk"
LASTMOD = sys.argv[1] if len(sys.argv) > 1 else None

PAGES = ["index", "about", "services", "prices", "testimonials", "contact",
         "privacy-policy", "cookie-policy"]
PRIORITY = {"index": "1.0", "services": "0.9", "prices": "0.9", "contact": "0.8",
            "about": "0.8", "testimonials": "0.7", "privacy-policy": "0.3",
            "cookie-policy": "0.3"}

# Russian <title> and meta description for each page.
RU_META = {
    "index": ("TRSvisa — иммиграционные консультации в Великобритании на русском",
              "Иммиграционные консультации и сопровождение в Великобритании на русском языке. "
              "TRSvisa — лицензия IAA уровня 3: от первой консультации до решения по делу."),
    "about": ("О компании — TRSvisa",
              "TRSvisa — иммиграционные консультанты с лицензией IAA уровня 3: сложные дела по "
              "иммиграции и гражданству, представительство в иммиграционных трибуналах."),
    "services": ("Услуги: визы и иммиграция в Великобританию — TRSvisa",
                 "Семейные визы и визы супругов, EUSS, гостевые визы и Global Talent, права "
                 "человека, убежище, спонсорские лицензии и рабочие визы в Великобританию."),
    "prices": ("Цены на иммиграционные консультации — TRSvisa",
               "Цены TRSvisa: первичная иммиграционная консультация от £200. Оценка вашей "
               "ситуации, рекомендации по следующим шагам и ориентир по стоимости."),
    "testimonials": ("Отзывы клиентов — TRSvisa",
                     "Отзывы клиентов TRSvisa о помощи с визами, ПМЖ (ILR) и сложными "
                     "иммиграционными делами в Великобритании."),
    "contact": ("Контакты — TRSvisa",
                "Свяжитесь с TRSvisa в Кардиффе: +44 7450 254380, info@trsvisa.co.uk или "
                "заявка на сайте, чтобы записаться на иммиграционную консультацию."),
    "privacy-policy": ("Политика конфиденциальности — TRSvisa",
                       "Как TRSvisa Ltd собирает, использует и защищает персональные данные, "
                       "отправленные через trsvisa.co.uk, и ваши права по законам Великобритании."),
    "cookie-policy": ("Политика cookies — TRSvisa",
                      "Какие cookies использует trsvisa.co.uk, зачем они нужны и как изменить "
                      "или отозвать согласие в любой момент."),
}


# Russian-only landing pages: content in _src/ru-only/<slug>.html, placed into the
# Services page shell (header, footer, cookie banner, scripts). Published at /ru/<slug>.html.
RU_ONLY = {
    "viza-supruga": ("Виза супруга в Великобританию — помощь на русском | TRSvisa",
                     "Виза супруга, партнёра, жениха или невесты в Великобританию: консультация на русском, "
                     "подготовка заявления, помощь после отказа. Лицензия IAA уровня 3."),
}
RU_ONLY_PRIORITY = "0.8"


def url_for(page, lang):
    if lang == "en":
        return SITE + "/" if page == "index" else f"{SITE}/{page}.html"
    return SITE + "/ru/" if page == "index" else f"{SITE}/ru/{page}.html"


def path_for(page, lang):
    return url_for(page, lang)[len(SITE):]


OPEN_RE = re.compile(r'<([a-zA-Z][a-zA-Z0-9]*)\b([^>]*)>')


def strip_lang(src, drop):
    """Remove every element whose class list contains lang-<drop>, with its content."""
    out, i = [], 0
    cls_re = re.compile(r'class="([^"]*)"')
    while True:
        m = OPEN_RE.search(src, i)
        if not m:
            out.append(src[i:])
            break
        cm = cls_re.search(m.group(2))
        if not cm or f"lang-{drop}" not in cm.group(1).split():
            out.append(src[i:m.end()])
            i = m.end()
            continue
        tag = m.group(1).lower()
        depth, j = 1, m.end()
        tag_re = re.compile(r'<(/?)' + tag + r'\b[^>]*>', re.I)
        while depth:
            t = tag_re.search(src, j)
            if not t:
                raise ValueError(f"unclosed <{tag}> near {src[m.start():m.start()+80]!r}")
            depth += -1 if t.group(1) else 1
            j = t.end()
        out.append(src[i:m.start()])
        i = j
    return "".join(out)


SETLANG_RE = re.compile(r"function setLang\(l\)\{.*?localStorage\.setItem\('trsvisa_lang',l\);\s*\}", re.S)
INIT_OLD = "(function(){var l=localStorage.getItem('trsvisa_lang')||'en';setLang(l);})();"


def build(page, lang):
    other = "ru" if lang == "en" else "en"
    ru_only = page in RU_ONLY
    if ru_only:
        shell = open(os.path.join(SRC, "services.html"), encoding="utf-8").read()
        body = open(os.path.join(SRC, "ru-only", page + ".html"), encoding="utf-8").read()
        a, b = shell.index('<div class="hero-banner">'), shell.index("<footer>")
        s = shell[:a] + body + "\n" + shell[b:]
    else:
        s = open(os.path.join(SRC, page + ".html"), encoding="utf-8").read()

    # Keep English price-category names for analytics on both versions.
    s = re.sub(r'<summary>(<span class="lang-en">([^<]*)</span>)',
               lambda m: f'<summary data-cat="{html.escape(m.group(2).strip(), quote=True)}">{m.group(1)}', s)
    s = s.replace("var el=d.querySelector('summary .lang-en');\n      var name=el?el.textContent.trim():'unknown';",
                  "var sm=d.querySelector('summary');\n      var name=(sm&&sm.getAttribute('data-cat'))||'unknown';")

    s = strip_lang(s, other)
    s = s.replace('<html lang="en">', f'<html lang="{lang}">', 1)
    s = s.replace("<body>", f'<body class="{lang}">', 1)

    # Language switcher: buttons now open the other-language page.
    new_setlang = ("function setLang(l){try{localStorage.setItem('trsvisa_lang',l);}catch(e){}"
                   f"if(l==='{lang}')return;"
                   "var a=document.querySelector('link[rel=\"alternate\"][hreflang=\"'+l+'\"]');"
                   "if(a)location.href=a.getAttribute('href');"
                   + ("else location.href='/services.html';}" if ru_only else "}"))
    s, n = SETLANG_RE.subn(lambda m: new_setlang, s)
    assert n == 1, (page, "setLang", n)
    init = ("(function(){document.querySelectorAll('.lang-btn').forEach(function(b){"
            f"b.classList.toggle('active',b.textContent.trim().toLowerCase()==='{lang}');}});"
            f"try{{localStorage.setItem('trsvisa_lang','{lang}');}}catch(e){{}}}})();")
    assert s.count(INIT_OLD) == 1, (page, "init")
    s = s.replace(INIT_OLD, init)

    # <head>: language links (+ remembered-language redirect on English pages).
    canon = re.search(r'<link rel="canonical" href="([^"]*)">', s).group(0)
    alts = (f'<link rel="alternate" hreflang="en" href="{url_for(page, "en")}">\n'
            f'<link rel="alternate" hreflang="ru" href="{url_for(page, "ru")}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{url_for(page, "en")}">')
    if ru_only:
        alts = f'<link rel="alternate" hreflang="ru" href="{url_for(page, "ru")}">'

    head_extra = alts
    if lang == "en":
        head_extra += ("\n<script>try{if(localStorage.getItem('trsvisa_lang')==='ru')"
                       f"location.replace('{path_for(page, 'ru')}');}}catch(e){{}}</script>")
    if lang == "ru":
        title, desc = RU_ONLY[page] if ru_only else RU_META[page]
        s = re.sub(r"<title>[^<]*</title>", f"<title>{html.escape(title, quote=False)}</title>", s, count=1)
        s = re.sub(r'<meta name="description" content="[^"]*">',
                   f'<meta name="description" content="{html.escape(desc)}">', s, count=1)
        s = re.sub(r'<meta property="og:title" content="[^"]*">',
                   f'<meta property="og:title" content="{html.escape(title)}">', s, count=1)
        s = re.sub(r'<meta property="og:description" content="[^"]*">',
                   f'<meta property="og:description" content="{html.escape(desc)}">', s, count=1)
        s = s.replace('<meta property="og:locale" content="en_GB">', '<meta property="og:locale" content="ru_RU">')
        s = s.replace('<meta property="og:image" content="https://trsvisa.co.uk/images/og-image-en.jpg">',
                      '<meta property="og:image" content="https://trsvisa.co.uk/images/og-image-ru.jpg">')
        s = re.sub(r'<meta property="og:url" content="[^"]*">',
                   f'<meta property="og:url" content="{url_for(page, "ru")}">', s, count=1)
        new_canon = f'<link rel="canonical" href="{url_for(page, "ru")}">'
        s = s.replace(canon, new_canon, 1)
        canon = new_canon
        # Paths from the /ru/ folder.
        s = s.replace('src="images/', 'src="/images/').replace('href="/"', 'href="/ru/"')
    s = s.replace(canon, canon + "\n" + head_extra, 1)

    src_name = ("ru-only/" + page) if ru_only else page
    s = s.replace("<!DOCTYPE html>", "<!DOCTYPE html>\n<!-- Generated from _src/" + src_name +
                  ".html by _tools/build_lang.py: edit the _src file and re-run the script -->", 1)
    return s


def main():
    os.makedirs(os.path.join(ROOT, "ru"), exist_ok=True)
    for page in PAGES:
        for lang in ("en", "ru"):
            dest = os.path.join(ROOT, page + ".html") if lang == "en" else os.path.join(ROOT, "ru", page + ".html")
            with open(dest, "w", encoding="utf-8") as f:
                f.write(build(page, lang))
    for page in RU_ONLY:
        with open(os.path.join(ROOT, "ru", page + ".html"), "w", encoding="utf-8") as f:
            f.write(build(page, "ru"))
    if LASTMOD:
        rows = []
        for page in PAGES:
            for lang in ("en", "ru"):
                links = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{url_for(page, l)}"/>'
                                for l in ("en", "ru"))
                rows.append(f'  <url><loc>{url_for(page, lang)}</loc>{links}<lastmod>{LASTMOD}</lastmod>'
                            f'<priority>{PRIORITY[page]}</priority></url>')
        for page in RU_ONLY:
            rows.append(f'  <url><loc>{url_for(page, "ru")}</loc><lastmod>{LASTMOD}</lastmod>'
                        f'<priority>{RU_ONLY_PRIORITY}</priority></url>')
        with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                    'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")
    print("built", len(PAGES) * 2 + len(RU_ONLY), "pages")


if __name__ == "__main__":
    main()
