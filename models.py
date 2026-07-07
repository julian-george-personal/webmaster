from dataclasses import dataclass


@dataclass
class ArchivedPage:
    domain: str
    url: str
    timestamp: str
    wayback_url: str
    html: str
