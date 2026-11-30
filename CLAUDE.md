# trsvisa.co.uk — how this site is built

- Static site on GitHub Pages (custom domain in CNAME).
- **Edit pages in `_src/`**, not the root or `ru/` HTML. Each `_src` page is bilingual:
  English and Russian text sit side by side in elements with class `lang-en` / `lang-ru`.
- Then run `python3 _tools/build_lang.py YYYY-MM-DD` (date = sitemap lastmod). It writes
  English pages to the root and Russian pages to `ru/`, each with only its own language,
  correct `<html lang>`, canonical, hreflang and Open Graph tags, and regenerates `sitemap.xml`.
  Russian titles/descriptions live in `RU_META` in that script.
- Folders starting with `_` are not published (Jekyll). Images are in `images/`.
- Analytics: GA4 `G-LEXHZV0FXJ`, loaded only after cookie consent. Events: phone_click,
  email_click, book_consultation_click, generate_lead (contact form), price_category_open,
  pricing_engaged (prices page; category taken from `summary[data-cat]`, always English).
- Never recompress or resize images without the owner's explicit approval.
