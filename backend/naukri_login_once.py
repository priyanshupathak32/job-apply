"""
Run this ONCE. Opens a browser, you log into Naukri manually (including
solving any CAPTCHA yourself), then this saves the session so
naukri_autofill.py can reuse it without you logging in every time.
"""
from playwright.sync_api import sync_playwright

STATE_FILE = "naukri_state.json"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://www.naukri.com/nlogin/login")

    print("Log in manually in the browser window (solve any CAPTCHA yourself).")
    input("Once you're fully logged in, press Enter here to save the session...")

    context.storage_state(path=STATE_FILE)
    print(f"Session saved to {STATE_FILE}")
    browser.close()
