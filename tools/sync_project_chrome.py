"""Sync project assets, navigation, contacts and footer from each homepage."""
import argparse
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
ROUTES = ("", "b2b-research-automation/", "hotel-ai-assistant/")
LANGS = ("en", "ru")


def take(pattern, source):
    matches = re.findall(pattern, source, re.S)
    if len(matches) != 1:
        raise ValueError(f"Expected one match for {pattern}, found {len(matches)}")
    return matches[0]


def block(name, content):
    return f"<!-- shared:{name} -->\n{content.strip()}\n<!-- /shared:{name} -->"


def replace_block(source, name, content):
    pattern = f"<!-- shared:{name} -->.*?<!-- /shared:{name} -->"
    take(pattern, source)
    return re.sub(pattern, lambda _: block(name, content), source, flags=re.S)


def chrome(home, html, lang):
    assets = take(r'(<link[^>]+https://fonts\.googleapis\.com[^>]+>.*?function toggleTheme\(\).*?</script>)', home)
    assets = re.sub(r'/theme\.css(?:\?[^"]*)?', '/theme.css?v=portfolio-projects-20261201', assets)
    nav = take(r'<nav id="navbar">.*?</nav>', home)
    home_url = "/" if lang == "en" else "/ru/"
    nav = nav.replace('href="#"', f'href="{home_url}"', 1)
    nav = re.sub(r'href="#(featured|skills|about)"', lambda m: f'href="{home_url}#{m[1]}"', nav)
    for locale in LANGS:
        path = urlsplit(take(rf'<link rel="alternate" hreflang="{locale}" href="([^"]+)"', html)).path
        nav, count = re.subn(
            rf'(<a\b[^>]*data-lang="{locale}"[^>]*?href=")[^"]+',
            lambda m: m[1] + path, nav,
        )
        if count != 1:
            raise ValueError(f"Missing {locale} language switcher")
    if lang == "ru":
        nav = nav.replace('aria-label="Theme"', 'aria-label="Переключить тему"')
    nav = nav.replace('<button ', '<button type="button" ', 1)
    contact = take(r'<section id="contact">.*?</section>', home)
    footer = take(r'<footer>.*?</footer>', home)
    for name, markup in (("assets", assets), ("nav", nav), ("contact", contact), ("footer", footer)):
        html = replace_block(html, name, markup)
    return html


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    stale = []
    for lang in LANGS:
        base = ROOT if lang == "en" else ROOT / "ru"
        home = (base / "index.html").read_text(encoding="utf-8")
        for route in ROUTES:
            p = base / "projects" / route / "index.html"
            original = p.read_text(encoding="utf-8")
            synced = chrome(home, original, lang)
            if original != synced:
                if args.check:
                    stale.append(str(p.relative_to(ROOT)))
                else:
                    p.write_text(synced, encoding="utf-8")
    if stale:
        raise SystemExit("Project layout out of sync: " + ", ".join(stale))


if __name__ == "__main__":
    main()
