import json
from abc import ABC, abstractmethod
from pathlib import Path

from models import ArchivedPage


class PageStore(ABC):
    @abstractmethod
    def save(self, page: ArchivedPage) -> str:
        """Persist the page and return a storage key/path."""

    @abstractmethod
    def exists(self, domain: str, timestamp: str) -> bool:
        """Return True if this page has already been saved."""

    @abstractmethod
    def visited_domains(self, year: int) -> set[str]:
        """Return all domains already saved for the given year."""


class LocalPageStore(PageStore):
    def __init__(self, output_dir: str | Path):
        self.root = Path(output_dir)
        self.root.mkdir(parents=True, exist_ok=True)
        self._index_path = self.root / "index.jsonl"

    def _page_path(self, domain: str, timestamp: str) -> Path:
        year = timestamp[:4]
        return self.root / year / domain / f"{timestamp}.html"

    def save(self, page: ArchivedPage) -> str:
        path = self._page_path(page.domain, page.timestamp)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page.html, encoding="utf-8", errors="replace")

        with self._index_path.open("a") as f:
            f.write(json.dumps({
                "domain":         page.domain,
                "url":            page.url,
                "timestamp":      page.timestamp,
                "wayback_url":    page.wayback_url,
                "html_bytes":     len(page.html),
                "path":           str(path),
                "quality_score":  page.quality.score if page.quality else None,
                "quality_flags":  page.quality.flags if page.quality else [],
            }) + "\n")

        year = page.timestamp[:4]
        with (self.root / year / "domains.txt").open("a") as f:
            f.write(page.domain + "\n")

        return str(path)

    def exists(self, domain: str, timestamp: str) -> bool:
        return self._page_path(domain, timestamp).exists()

    def visited_domains(self, year: int) -> set[str]:
        path = self.root / str(year) / "domains.txt"
        if not path.exists():
            return set()
        return set(path.read_text().splitlines())


# To add S3 support, implement PageStore:
#
# class S3PageStore(PageStore):
#     def __init__(self, bucket: str, prefix: str = "2009"):
#         self.s3     = boto3.client("s3")
#         self.bucket = bucket
#         self.prefix = prefix
#
#     def _key(self, domain, timestamp):
#         return f"{self.prefix}/{domain}/{timestamp}.html.gz"
#
#     def save(self, page):
#         key = self._key(page.domain, page.timestamp)
#         self.s3.put_object(
#             Bucket=self.bucket, Key=key,
#             Body=gzip.compress(page.html.encode("utf-8", errors="replace")),
#             ContentEncoding="gzip", ContentType="text/html",
#         )
#         return key
#
#     def exists(self, domain, timestamp):
#         try:
#             self.s3.head_object(Bucket=self.bucket, Key=self._key(domain, timestamp))
#             return True
#         except self.s3.exceptions.ClientError:
#             return False
#
#     def visited_domains(self, year):
#         try:
#             obj = self.s3.get_object(Bucket=self.bucket, Key=f"{self.prefix}/domains_{year}.txt")
#             return set(obj["Body"].read().decode().splitlines())
#         except self.s3.exceptions.ClientError:
#             return set()
