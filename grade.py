import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

_MOJIBAKE = re.compile(r'â€|Ã©|Ã |Ã¨|Â·')
_WAYBACK_ERRORS = [
    "page cannot be crawled or displayed",
    "this page is not available",
    "wayback machine doesn't have this page",
    "page cannot be displayed",
]
_FACTORS = {
    "encoding:replacement_chars": 0.50,
    "encoding:mojibake":          0.70,
    "content:too_short":          0.10,
    "structure:no_title":         0.85,
    "images:all_broken":          0.85,
}


@dataclass
class PageQuality:
    score: float
    flags: list[str] = field(default_factory=list)


def grade_page(html: str) -> PageQuality:
    flags = []

    if html.count("�") / max(len(html), 1) > 0.01:
        flags.append("encoding:replacement_chars")
    if _MOJIBAKE.search(html):
        flags.append("encoding:mojibake")

    soup = BeautifulSoup(html, "html.parser")
    visible = soup.get_text(" ", strip=True)

    if any(phrase in visible.lower() for phrase in _WAYBACK_ERRORS):
        return PageQuality(score=0.0, flags=["content:wayback_error"])

    if len(visible) < 200:
        flags.append("content:too_short")

    title = soup.find("title")
    if not title or not title.get_text(strip=True):
        flags.append("structure:no_title")

    imgs = soup.find_all("img")
    if imgs:
        broken = [i for i in imgs if not i.get("src") or i["src"].strip() in ("", "#")]
        if len(broken) == len(imgs):
            flags.append("images:all_broken")

    score = 1.0
    for f in flags:
        score *= _FACTORS[f]
    return PageQuality(score=score, flags=flags)
