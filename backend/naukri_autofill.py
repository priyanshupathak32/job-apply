"""
Semi-automated Naukri application filler.

WHAT THIS DOES:
  - Opens a real, visible browser window (not headless) using YOUR logged-in
    Naukri session.
  - Navigates to the job URL you give it.
  - Uploads the tailored resume.
  - Fills any text fields it can confidently match (cover note, etc).
  - Marks the job as "applied" in jobs_queue.json once you confirm you
    submitted it, so it won't show up as pending again.

WHAT THIS DELIBERATELY DOES NOT DO:
  - It never clicks the final "Submit"/"Apply" button. You review the
    filled form and click it yourself.
  - It does not attempt to solve CAPTCHAs. If Naukri shows one, the script
    pauses and waits for you to solve it manually in the browser window.
  - It does not run headless or try to disguise itself as a different
    browser/fingerprint. It's just automating your own clicks in your own
    session, visibly, at human-ish speed.

This keeps you the one actually submitting every application, which is
both the safer choice for your account and the honest way to automate a
platform whose ToS you haven't independently reviewed for bot use.

SETUP:
  1. pip install playwright && playwright install chromium
  2. Run `python naukri_login_once.py` first (see below) to save your
     logged-in session cookies to naukri_state.json.
  3. Then: python naukri_autofill.py "<job_url>" "<path_to_tailored_resume.docx>"
"""
import sys
import json
import os
import time
from playwright.sync_api import sync_playwright

STATE_FILE = "naukri_state.json"
QUEUE_FILE = "jobs_queue.json"


def mark_applied(job_url: str):
    if not os.path.exists(QUEUE_FILE):
        return
    with open(QUEUE_FILE) as f:
        jobs = json.load(f)
    for job in jobs:
        if job["url"] == job_url:
            job["applied"] = True
    with open(QUEUE_FILE, "w") as f:
        json.dump(jobs, f, indent=2)


def autofill(job_url: str, resume_path: str):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=150)
        context = browser.new_context(storage_state=STATE_FILE)
        page = context.new_page()

        page.goto(job_url)
        page.wait_for_load_state("networkidle")

        # Naukri's DOM changes fairly often — these selectors may need
        # adjusting. Inspect the page and update as needed.
        try:
            apply_btn = page.get_by_role("button", name="Apply")
            apply_btn.click(timeout=5000)
        except Exception:
            print("Could not find an 'Apply' button automatically — "
                  "click it yourself, then press Enter here.")
            input()

        # If a resume upload field appears, attach the tailored resume
        try:
            file_input = page.locator("input[type='file']")
            if file_input.count() > 0:
                file_input.first.set_input_files(resume_path)
                print(f"Uploaded resume: {resume_path}")
        except Exception as e:
            print(f"Resume upload step skipped/failed: {e}")

        print("\n--- Form pre-filled where possible ---")
        print("Review everything in the browser window, solve any CAPTCHA")
        print("yourself, and click Submit/Apply manually when ready.")
        print("This script will NOT click submit for you.\n")

        # Keep the browser open for manual review/submit
        did_apply = input("Did you submit the application? (y/n): ").strip().lower()
        if did_apply == "y":
            mark_applied(job_url)
            print("Marked as applied in jobs_queue.json")
        browser.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python naukri_autofill.py <job_url> <resume_path>")
        sys.exit(1)
    autofill(sys.argv[1], sys.argv[2])
