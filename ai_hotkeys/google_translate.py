from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .browser import open_url
from .config import Config


def build_translate_url(config: Config, text: str) -> str:
    parts = urlsplit(config.translate.url)
    query = parse_qsl(parts.query, keep_blank_values=True)
    query.extend(
        (
            ("sl", config.translate.source_language),
            ("tl", config.translate.target_language),
            ("text", text),
            ("op", "translate"),
        )
    )
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def open_translate(config: Config, text: str | None = None) -> None:
    url = build_translate_url(config, text) if text is not None else config.translate.url
    open_url(config, url)
