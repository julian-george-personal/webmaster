import argparse
import sys

from fetch import fetch_pages
from storage import LocalPageStore


def main():
    parser = argparse.ArgumentParser(description="Fetch archived pages from the Wayback Machine.")
    parser.add_argument("total", type=int, help="Number of pages to fetch")
    parser.add_argument("--year", type=int, default=2009, help="Archive year to fetch from (default: 2009)")
    parser.add_argument("--output", default="output", help="Output directory (default: ./output)")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds between Wayback requests (default: 1.0)")
    parser.add_argument("--cdx-delay", type=float, default=2.0, help="Seconds between CDX queries (default: 2.0)")
    parser.add_argument("--cdx-batch", type=int, default=3, help="CDX rows per query (default: 3)")
    if len(sys.argv) == 1:
        parser.print_help()
        return

    args = parser.parse_args()

    store = LocalPageStore(args.output)
    saved = fetch_pages(
        store=store,
        total=args.total,
        year=args.year,
        cdx_batch_size=args.cdx_batch,
        delay=args.delay,
        cdx_delay=args.cdx_delay,
    )
    print(f"\nDone. {saved} pages saved to {args.output}/")


if __name__ == "__main__":
    main()
