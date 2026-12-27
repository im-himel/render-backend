import html
import os
from info import BOT_USERNAME, SUPPORT, CHANNEL

# Landing page served at "/". The template uses plain __PLACEHOLDERS__ (no Jinja) so the
# CSS/JS braces inside it can never be misparsed; every value is HTML-escaped before insertion.
_TEMPLATE_PATH = os.path.join("web", "template", "landing.html")
_cache = None


def _build() -> str:
    with open(_TEMPLATE_PATH, encoding="utf-8") as f:
        page = f.read()
    values = {
        "__BOT_USERNAME__": (BOT_USERNAME or "").lstrip("@"),
        "__SUPPORT_URL__": SUPPORT or "#",
        "__CHANNEL_URL__": CHANNEL or "#",
    }
    for key, value in values.items():
        page = page.replace(key, html.escape(value, quote=True))
    return page


def render_landing_page() -> str:
    """Return the rendered landing page (built once, then cached in memory)."""
    global _cache
    if _cache is None:
        _cache = _build()
    return _cache
