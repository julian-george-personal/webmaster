# webmaster

Fetches archived 2009 web pages from the Wayback Machine, sampling one page per unique domain.

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py <total> [--output DIR] [--delay SECS] [--cdx-batch N]
```

| Argument | Default | Description |
|---|---|---|
| `total` | required | Number of pages to fetch |
| `--output` | `./output` | Directory to write pages to |
| `--delay` | `1.0` | Seconds between Wayback requests |
| `--cdx-batch` | `500` | CDX rows fetched per query |

**Examples:**

```bash
python main.py 100
python main.py 500 --output ./data --delay 2.0
```

## Output

```
output/
  index.jsonl           # metadata for every saved page
  example.com/
    20090314152233.html.gz
  nytimes.com/
    20090601093012.html.gz
```

## Extending storage

To write to S3 instead of local disk, implement the `PageStore` ABC in `storage.py` and swap `LocalPageStore` for your implementation in `main.py`. A skeleton `S3PageStore` is included as a comment in `storage.py`.
