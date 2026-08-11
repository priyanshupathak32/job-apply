# Resume Tailor + Naukri Semi-Auto Apply

## What this actually is

1. **Tailoring engine** — fully automated. Paste your base resume + a JD,
   get back a Claude-tailored `.docx`, no manual intervention needed.
2. **Naukri pre-fill helper** — semi-automated. Opens a real browser under
   your own logged-in session, uploads the tailored resume, fills what it
   can, and then **you** review and click Submit.

There is no "fully automatic submit while I sleep" mode here, on purpose:
Naukri (like most job boards) detects and can ban accounts for bot-driven
submissions, and CAPTCHA-solving automation isn't something I'll build
regardless of the target site. This gets you ~90% of the time savings
(no re-typing forms, no re-tailoring resumes by hand) while keeping a
human in the loop for the actual submit.

## Setup

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
playwright install chromium

export ANTHROPIC_API_KEY=your_key_here

# Optional: use Groq (cheaper/faster, e.g. for tailoring a big batch of
# scraped jobs) instead of Claude. Leave TAILOR_PROVIDER unset to keep
# using Claude, which stays the default for quality reasons.
export TAILOR_PROVIDER=groq
export GROQ_API_KEY=your_groq_key_here

# Terminal 1: start the API
uvicorn main:app --reload --port 8000

# Terminal 2 (one-time): save your Naukri login session
python naukri_login_once.py
```

Then open `frontend/index.html` in your browser (just double-click it,
no server needed for the static frontend).

## Applying to a job (manual JD)

1. Paste base resume + JD into the frontend, click "Tailor Resume".
2. Download the generated `tailored_resume.docx`.
3. Run:
   ```
   python naukri_autofill.py "<job_url>" "<path_to_tailored_resume.docx>"
   ```
4. Review the pre-filled form in the browser window that opens, solve any
   CAPTCHA yourself, click Submit.

## Finding jobs automatically (no manual searching)

Instead of hunting for listings yourself:

```bash
# 1. Search + scrape matching jobs into a queue
python naukri_job_search.py "backend developer" "Delhi NCR" --pages 2

# 2. Filter out noise before spending API calls tailoring resumes for
#    jobs you don't actually want (Naukri's search is loose — you'll
#    often get unrelated titles mixed in)
python filter_queue.py --dry-run --include "backend,python,api" --exclude "intern,associate"
# check the KEEP/DROP preview, adjust keywords, then run without --dry-run

# 3. Tailor your resume for every remaining job in the queue
python process_queue.py base_resume.pdf "Your Name" "email · phone · linkedin"

# 4. Open jobs_queue.json, pick which ones you actually want, then run
#    the generated apply script for each one:
./apply_commands/0_Some_Job_Title.sh
```

This still stops short of full auto-submit for the same reason as before —
you get a pre-filled, pre-tailored queue of *real matches* instead of
scrolling Naukri yourself, but you decide which ones to actually send and
click the final Submit each time. That's the boundary I'll build up to.

Note: `naukri_job_search.py`'s CSS selectors (`div.cust-job-tuple`, etc.)
match Naukri's layout as of now — if they change their markup, open the
search page, inspect a job card, and update the selectors accordingly.

## Known rough edges (Naukri's DOM changes often)

- Selectors in `naukri_autofill.py` (the "Apply" button, file input) may
  need small tweaks if Naukri updates their UI — inspect the page and
  adjust the `page.get_by_role(...)` / `page.locator(...)` calls.
- Some listings use a multi-step application modal (screening questions,
  etc). The script currently handles resume upload + generic Apply click;
  extending it to answer screening questions is the natural next step
  once you see which questions actually show up for your target roles.
- Works the same way for other job sites (LinkedIn, Indeed, etc.) — you'd
  duplicate `naukri_autofill.py` with selectors for that site's DOM.

## Extending

- Store JD + tailored resume pairs in a small SQLite/Postgres table if you
  want an application history/tracker later.
- Add a `/parse-jd-url` endpoint that fetches + extracts JD text from a
  job URL automatically, so you don't have to copy-paste the description.
