from __future__ import annotations

from cnc_tool_manager.fetcher import HttpFetcher
from cnc_tool_manager.models import ToolRecord
from cnc_tool_manager.parsers import HaasParser, MscParser, ParserError, ToolParser


PARSERS: tuple[ToolParser, ...] = (HaasParser(), MscParser())


def parser_for_url(url: str) -> ToolParser:
    for parser in PARSERS:
        if parser.supports(url):
            return parser
    raise ParserError(f"No parser available for URL: {url}")


def parse_tool_url(url: str, fetcher: HttpFetcher | None = None) -> ToolRecord:
    parser = parser_for_url(url)
    active_fetcher = fetcher or HttpFetcher()
    html = active_fetcher.get_html(url)
    return parser.parse(html, url)
