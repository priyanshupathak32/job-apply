"""
Searches Naukri for jobs matching your criteria and saves them to a
queue file, so you don't have to manually go find each listing.

WHAT THIS DOES:
  - Uses your saved logged-in session (naukri_state.json).
  - Opens the search results and PAUSES so you can apply Naukri's own
    filters (experience, salary, company, etc.) in the browser yourself —
    scraping only starts once you confirm.
  - Scrapes each result: title, company, location, job URL, and the
    full job description text.
  - Saves everything to jobs_queue.json so the rest of the pipeline
    (tailor -> autofill) can work through them one by one.

WHAT THIS DOES NOT DO:
  - It does not apply to anything itself. Finding jobs and applying to
    them are kept as separate steps so you always see the queue before
    anything gets submitted.
  - It paces requests like a human browsing (random small delays) rather
    than hammering the site, and runs a real visible browser under your
    own session — not a headless scraper impersonating something else.

Usage:
  python naukri_job_search.py "backend developer" "Delhi NCR" --pages 2
"""
import sys
import json
import os
import time
import random
import argparse
from playwright.sync_api import sync_playwright

STATE_FILE = "naukri_state.json"
QUEUE_FILE = "jobs_queue.json"


def human_pause(a=1.5, b=3.5):
    time.sleep(random.uniform(a, b))


def search_jobs(keywords: str, location: str, pages: int = 1):
    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=100)
        context = browser.new_context(storage_state=STATE_FILE)
        page = context.new_page()

        search_url = (
            "https://www.naukri.com/"
            f"{keywords.replace(' ', '-')}-jobs-in-{location.replace(' ', '-')}"
        )
        page.goto(search_url)
        page.wait_for_load_state("networkidle")
        human_pause()

        print("\nBrowser is open on the search results.")
        print("Apply any filters you want (experience, salary, company, etc.)")
        print("using Naukri's own filter panel in the browser window.")
        input("Once the results look right, press Enter here to start scraping...\n")

        for page_num in range(pages):
            # Job cards on Naukri are typically in article/list elements
            # with a title link. Selector may need adjusting if their
            # markup changes — inspect and update as needed.
            cards = page.locator("div.cust-job-tuple")
            count = cards.count()
            print(f"Page {page_num + 1}: found {count} listings")

            for i in range(count):
                card = cards.nth(i)
                try:
                    title_el = card.locator("a.title")
                    title = title_el.inner_text().strip()
                    job_url = title_el.get_attribute("href")
                    company = card.locator("a.comp-name").inner_text().strip()
                    loc_text = card.locator(".locWdth").inner_text().strip()

                    results.append({
                        "title": title,
                        "company": company,
                        "location": loc_text,
                        "url": job_url,
                        "job_description": None,  # filled in below
                    })
                except Exception as e:
                    print(f"Skipped a card (layout mismatch): {e}")

            human_pause()

            # go to next page if requested
            if page_num < pages - 1:
                first_title_before = cards.nth(0).locator("a.title").inner_text().strip() if count > 0 else None
                try:
                    next_btn = page.get_by_label("Next")
                    next_btn.click()
                    page.wait_for_load_state("networkidle")
                    human_pause()

                    # verify the page actually changed — if the first job
                    # title is identical, the click didn't advance anything
                    new_cards = page.locator("div.cust-job-tuple")
                    first_title_after = new_cards.nth(0).locator("a.title").inner_text().strip() if new_cards.count() > 0 else None
                    if first_title_after == first_title_before:
                        print("Next page click didn't seem to advance — stopping to avoid duplicate scraping.")
                        break
                except Exception:
                    print("No next page found, stopping.")
                    break

        # Dedupe within this run's own results (in case pagination repeated
        # a page, or Naukri showed overlapping listings across pages)
        seen_urls = set()
        deduped = []
        for job in results:
            if job["url"] not in seen_urls:
                seen_urls.add(job["url"])
                deduped.append(job)
        if len(deduped) < len(results):
            print(f"Removed {len(results) - len(deduped)} duplicate listings from this run.")
        results = deduped

        # Now visit each job to pull the full JD text
        for job in results:
            try:
                jd_page = context.new_page()
                jd_page.goto(job["url"])
                jd_page.wait_for_load_state("networkidle")
                human_pause(1.0, 2.0)
                jd_text = jd_page.locator("div.styles_JDC__dang-inner-html__h0K4t, .job-desc").inner_text()
                job["job_description"] = jd_text.strip()
                jd_page.close()
            except Exception as e:
                print(f"Could not fetch JD for {job['title']}: {e}")

        browser.close()

    # Merge with existing queue instead of overwriting — keeps jobs you've
    # already tailored/applied to, skips duplicates by URL.
    existing = []
    if os.path.exists(QUEUE_FILE):
        with open(QUEUE_FILE) as f:
            existing = json.load(f)

    existing_urls = {job["url"] for job in existing}
    new_jobs = [job for job in results if job["url"] not in existing_urls]

    merged = existing + new_jobs

    with open(QUEUE_FILE, "w") as f:
        json.dump(merged, f, indent=2)

    print(f"\n{len(new_jobs)} new jobs added, {len(results) - len(new_jobs)} duplicates skipped.")
    print(f"Queue now has {len(merged)} total jobs in {QUEUE_FILE}")
    return merged


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("keywords", help='e.g. "backend developer"')
    parser.add_argument("location", help='e.g. "Delhi NCR"')
    parser.add_argument("--pages", type=int, default=1)
    args = parser.parse_args()

    search_jobs(args.keywords, args.location, args.pages)
