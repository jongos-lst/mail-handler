"""HTML sanitizer for rendered email bodies.

`sanitize_html` runs raw Gmail HTML through bleach with an allowlist tuned for
marketing/transactional mail (tables, inline styles, common tags), caps output
size, and returns `None` for empty input so callers can pass raw Gmail values
directly without pre-checking.
"""

from __future__ import annotations

import bleach
from bleach.css_sanitizer import CSSSanitizer

ALLOWED_TAGS = [
    "p", "br", "hr", "span", "div", "a", "img",
    "ul", "ol", "li", "strong", "em", "b", "i", "u", "s",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "blockquote", "pre", "code",
    "table", "thead", "tbody", "tr", "td", "th",
    "center", "font",
    "style",
]

ALLOWED_ATTRS = {
    "*": ["style", "class", "id", "title", "dir", "align"],
    "a": ["href", "target", "rel"],
    "img": ["src", "alt", "width", "height"],
    "td": ["colspan", "rowspan", "align", "valign", "bgcolor", "width"],
    "th": ["colspan", "rowspan", "align", "valign", "bgcolor", "width"],
    "table": ["border", "cellpadding", "cellspacing", "width", "align", "bgcolor"],
    "font": ["color", "face", "size"],
}

_css_sanitizer = CSSSanitizer(allowed_css_properties=[
    "color", "background-color", "font-size", "font-family", "font-weight",
    "text-align", "text-decoration",
    "padding", "padding-top", "padding-right", "padding-bottom", "padding-left",
    "margin", "margin-top", "margin-right", "margin-bottom", "margin-left",
    "border", "border-color", "border-width", "border-style",
    "width", "height", "display", "line-height",
])


def sanitize_html(raw: str | None, max_bytes: int = 512_000) -> str | None:
    if not raw:
        return None
    cleaned = bleach.clean(
        raw,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRS,
        protocols=["http", "https", "mailto", "cid", "data"],
        css_sanitizer=_css_sanitizer,
        strip=True,
    )
    if len(cleaned.encode("utf-8")) > max_bytes:
        cleaned = cleaned.encode("utf-8")[:max_bytes].decode("utf-8", errors="ignore")
        cleaned += "\n<!-- TRUNCATED -->"
    return cleaned
