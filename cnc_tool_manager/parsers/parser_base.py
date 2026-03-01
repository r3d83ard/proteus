from __future__ import annotations

from abc import ABC, abstractmethod
from urllib.parse import urlparse

from cnc_tool_manager.models import ToolRecord


class ParserError(RuntimeError):
    pass


class ParserBlockedError(ParserError):
    pass


class ToolParser(ABC):
    vendor: str = ""
    domains: tuple[str, ...] = ()

    def supports(self, url: str) -> bool:
        hostname = urlparse(url).netloc.lower()
        return any(hostname == domain or hostname.endswith(f".{domain}") for domain in self.domains)

    @abstractmethod
    def parse(self, html: str, url: str) -> ToolRecord:
        raise NotImplementedError
