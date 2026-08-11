"""
Works through jobs_queue.json (produced by naukri_job_search.py) and
tailors your resume for every job in it, saving each tailored .docx
alongside the job info. You then just run naukri_autofill.py against
whichever ones you actually want to apply to.

Usage:
  python process_queue.py "path/to/base_resume.txt" "Your Name" "email · phone · linkedin"
"""
import sys
import json
import os

from tailor import tailor_resume
from build_docx import build_resume_docx

QUEUE_FILE = "jobs_queue.json"
OUTPUT_DIR = "tailored_for_queue"
COMMANDS_DIR = "apply_commands"


def read_resume_text(path: str) -> str:
    if path.lower().endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        with open(path) as f:
            return f.read()


def process(base_resume_path: str, name: str, contact_line: str):
    with open(QUEUE_FILE) as f:
        jobs = json.load(f)

    # Safety net: dedupe by URL in case the queue ever picks up repeats
    seen = set()
    deduped_jobs = []
    for job in jobs:
        if job["url"] not in seen:
            seen.add(job["url"])
            deduped_jobs.append(job)
    if len(deduped_jobs) < len(jobs):
        print(f"Removed {len(jobs) - len(deduped_jobs)} duplicate jobs from queue.")
    jobs = deduped_jobs

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(COMMANDS_DIR, exist_ok=True)
    base_resume = read_resume_text(base_resume_path)

    for i, job in enumerate(jobs):
        if job.get("tailored_resume_path") and job.get("apply_script"):
            print(f"Skipping (already tailored): {job['title']}")
            continue
        if not job.get("job_description"):
            print(f"Skipping (no JD scraped): {job['title']}")
            continue

        print(f"[{i+1}/{len(jobs)}] Tailoring for: {job['title']} @ {job['company']}")
        try:
            tailored = tailor_resume(base_resume, job["job_description"])
            safe_title = "".join(c if c.isalnum() else "_" for c in job["title"])[:40]
            out_path = os.path.join(OUTPUT_DIR, f"{i}_{safe_title}.docx")
            build_resume_docx(name, contact_line, tailored, out_path)
            job["tailored_resume_path"] = out_path
            job["match_notes"] = tailored.get("match_notes")

            # Write a ready-to-run script for this specific job, so there's
            # no manual copy-pasting of the URL/resume path needed.
            cmd_path = os.path.join(COMMANDS_DIR, f"{i}_{safe_title}.sh")
            with open(cmd_path, "w") as f:
                f.write("#!/bin/bash\n")
                f.write(f'# {job["title"]} @ {job["company"]}\n')
                f.write(f'cd "$(dirname "$0")/.."\n')
                f.write(f'python3 naukri_autofill.py "{job["url"]}" "{out_path}"\n')
            os.chmod(cmd_path, 0o755)
            job["apply_script"] = cmd_path
        except Exception as e:
            print(f"  Failed: {e}")

    with open(QUEUE_FILE, "w") as f:
        json.dump(jobs, f, indent=2)

    print(f"\nDone. Review {QUEUE_FILE} — each job now has a tailored_resume_path.")
    print(f"Ready-to-run apply scripts are in {COMMANDS_DIR}/ — just run e.g.:")
    print(f"  ./{COMMANDS_DIR}/0_Some_Job_Title.sh")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print('Usage: python process_queue.py <base_resume.txt> "<Your Name>" "<contact line>"')
        sys.exit(1)
    process(sys.argv[1], sys.argv[2], sys.argv[3])
