import base64
import random
import string
import time
import zlib
from urllib.parse import urlparse

import requests
import tldextract

from grade import grade_page
from models import ArchivedPage
from storage import PageStore

CDX_API = "http://web.archive.org/cdx/search/cdx"
WAYBACK = "http://web.archive.org/web"


def _registrable_domain(url: str) -> str:
    ext = tldextract.extract(url)
    if not ext.domain or not ext.suffix:
        return ""
    return f"{ext.domain}.{ext.suffix}"


def _hostname(url: str) -> str:
    return urlparse(url).hostname or ""


_TLDS = ["com", "net", "org", "info", "biz"]


def _random_resume_key(year: int) -> str:
    # The CDX index is sorted by SURT key, so jumping to a random SURT position
    # gives uniform random sampling. Format confirmed by inspecting real resumeKeys:
    # zlib(f"{tld},{domain})/ {14-digit-timestamp}"), then URL-safe base64, no padding.
    length = random.randint(3, 10)
    chars = string.ascii_lowercase + string.digits
    domain = "".join(random.choices(chars, k=length))
    tld = random.choice(_TLDS)
    month = random.randint(1, 12)
    day = random.randint(1, 28)
    raw = f"{tld},{domain})/ {year}{month:02d}{day:02d}000000"
    return base64.urlsafe_b64encode(zlib.compress(raw.encode())).decode().rstrip("=")


_SESSION = requests.Session()
_SESSION.headers["User-Agent"] = "webmaster-archiver/1.0 (research; contact via github)"


def _fetch_cdx_batch(resume_key: str, limit: int, year: int) -> list[list[str]]:
    params = {
        "url":          "http://",
        "matchType":    "prefix",
        "resumeKey":    resume_key,
        "from":         f"{year}0101",
        "to":           f"{year}1231",
        "output":       "json",
        "fl":           "timestamp,original,statuscode,mimetype",
        "filter":       ["statuscode:200", "mimetype:text/html"],
        "limit":        limit,
        "collapse":     "urlkey",
    }
    r = _SESSION.get(CDX_API, params=params, timeout=30)
    if r.status_code == 429:
        raise requests.HTTPError("429 rate limited", response=r)
    r.raise_for_status()
    rows = r.json()
    return rows[1:] if rows else []


def _fetch_wayback_page(timestamp: str, url: str, timeout: int = 15) -> tuple[str, str]:
    wayback_url = f"{WAYBACK}/{timestamp}/{url}"
    r = _SESSION.get(wayback_url, timeout=timeout, allow_redirects=True)
    r.raise_for_status()
    return r.text, wayback_url


def fetch_pages(
    store: PageStore,
    total: int,
    year: int = 2009,
    cdx_batch_size: int = 500,
    delay: float = 1.0,
    cdx_delay: float = 2.0,
) -> int:
    """Fetch up to `total` pages (one per unique domain+year) and persist via `store`."""
    saved = 0
    seen_domains: set[str] = store.visited_domains(year)

    if seen_domains:
        print(f"Resuming — skipping {len(seen_domains)} already-visited domains for {year}.")

    while saved < total:
        resume_key = _random_resume_key(year)
        print(f"CDX query resumeKey={resume_key[:20]}… limit={cdx_batch_size}")
        try:
            rows = _fetch_cdx_batch(resume_key, cdx_batch_size, year)
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 429:
                print(f"  Rate limited — backing off 60s")
                time.sleep(60)
            else:
                print(f"  CDX error: {e} — retrying in 10s")
                time.sleep(10)
            continue
        except requests.RequestException as e:
            print(f"  CDX error: {e} — retrying in 10s")
            time.sleep(10)
            continue

        if not rows:
            print(f"  No results at this position, trying another.")

            time.sleep(cdx_delay)
            continue

        time.sleep(cdx_delay)

        for timestamp, url, *_ in rows:
            if saved >= total:
                break

            reg_domain = _registrable_domain(url)
            if not reg_domain or reg_domain in seen_domains:
                continue
            seen_domains.add(reg_domain)

            hostname = _hostname(url)
            if not hostname:
                continue

            if store.exists(hostname, timestamp):
                print(f"  skip (exists) {hostname}")
                continue

            try:
                html, wayback_url = _fetch_wayback_page(timestamp, url)
            except requests.RequestException as e:
                print(f"  fetch error {url}: {e}")
                time.sleep(delay)
                continue

            quality = grade_page(html)
            if quality.score < 0.5:
                print(f"  skip (score={quality.score:.2f}) {hostname}")
                continue

            key = store.save(ArchivedPage(
                domain=hostname,
                url=url,
                timestamp=timestamp,
                wayback_url=wayback_url,
                html=html,
                quality=quality,
            ))
            saved += 1
            print(f"  [{saved}/{total}] {hostname} → {key} (score={quality.score:.2f})")
            time.sleep(delay)

    return saved
