from __future__ import annotations

from dataclasses import dataclass, field

from grade import PageQuality


@dataclass
class ArchivedPage:
    domain: str
    url: str
    timestamp: str
    wayback_url: str
    html: str
    quality: PageQuality | None = None
