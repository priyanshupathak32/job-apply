"""
Filters jobs_queue.json down to jobs you actually want, BEFORE spending
API calls tailoring resumes for junk results Naukri's search included.

Usage:
  # keep only jobs whose title matches at least one include keyword,
  # and drop any whose title matches an exclude keyword
  python3 filter_queue.py --include "ai,ml,machine learning,data scientist" \\
                           --exclude "audit,assurance,operations executive,associate"

  # just preview what would be kept/dropped without changing the file
  python3 filter_queue.py --include "..." --exclude "..." --dry-run
"""
import json
import argparse

QUEUE_FILE = "jobs_queue.json"


def matches_any(text: str, keywords: list) -> bool:
    text = text.lower()
    return any(kw.strip().lower() in text for kw in keywords if kw.strip())


def filter_jobs(include: list, exclude: list, dry_run: bool):
    with open(QUEUE_FILE) as f:
        jobs = json.load(f)

    kept, dropped = [], []
    for job in jobs:
        title = job.get("title", "")

        if exclude and matches_any(title, exclude):
            dropped.append(job)
            continue
        if include and not matches_any(title, include):
            dropped.append(job)
            continue
        kept.append(job)

    print(f"KEEP ({len(kept)}):")
    for j in kept:
        print(f"  - {j['title']} @ {j['company']}")

    print(f"\nDROP ({len(dropped)}):")
    for j in dropped:
        print(f"  - {j['title']} @ {j['company']}")

    if dry_run:
        print("\n(dry run — jobs_queue.json not modified)")
        return

    with open(QUEUE_FILE, "w") as f:
        json.dump(kept, f, indent=2)
    print(f"\njobs_queue.json updated: {len(kept)} jobs kept, {len(dropped)} removed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--include", default="", help="comma-separated keywords; title must match at least one")
    parser.add_argument("--exclude", default="", help="comma-separated keywords; title must match none")
    parser.add_argument("--dry-run", action="store_true", help="preview only, don't modify the file")
    args = parser.parse_args()

    filter_jobs(args.include.split(","), args.exclude.split(","), args.dry_run)
