"""
Resume tailoring engine.
Takes a base resume (plain text) + a job description, and returns a
tailored version of the resume.

Supports two providers, switchable via env var TAILOR_PROVIDER:
  - "anthropic" (default) - Claude Sonnet 5. Best fact-preservation quality,
    which matters most for a resume — this stays the default.
  - "groq"      - Llama 3.3 70B on Groq. Much cheaper and very fast, useful
    if you're processing a big jobs_queue.json (dozens of JDs at once) and
    want to keep costs/latency down. Slightly more prone to drifting small
    details (numbers, exact tech names) during rewriting than Sonnet, so
    it's worth spot-checking output more carefully when using this path.

IMPORTANT: This only REWRITES text. It never invents new companies,
titles, dates, or skills you don't already have in your base resume —
the prompt is deliberately constrained to prevent fabrication, on both
providers.
"""
import os
import json

PROVIDER = os.environ.get("TAILOR_PROVIDER", "anthropic")  # "anthropic" or "groq"

ANTHROPIC_MODEL = "claude-sonnet-5"
GROQ_MODEL = "openai/gpt-oss-120b"

if PROVIDER == "anthropic":
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
elif PROVIDER == "groq":
    from groq import Groq
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
else:
    raise ValueError(f"Unknown TAILOR_PROVIDER: {PROVIDER}")

TAILOR_SYSTEM_PROMPT = """You are a resume tailoring assistant. You will be given a
candidate's BASE RESUME and a JOB DESCRIPTION.

Your job: rewrite the resume's summary and bullet points so they emphasize
the skills/experience most relevant to the job description, using
terminology that mirrors the JD where truthfully applicable.

HARD RULES:
- Never invent companies, job titles, dates, degrees, or skills not present
  in the base resume.
- Never change numbers/metrics (dates, percentages, counts) unless fixing
  an obvious typo.
- You may reorder bullets, rephrase for relevance, and adjust the summary.
- You may drop bullets that are irrelevant to this JD if the resume is
  getting long, but never drop more than necessary.
- Output ONLY valid JSON, no markdown fences, no preamble.

Output schema:
{
  "summary": "string",
  "sections": [
    {"heading": "string", "bullets": ["string", ...]}
  ],
  "match_notes": "1-2 sentences on what you emphasized and why"
}
"""


def tailor_resume(base_resume_text: str, job_description: str) -> dict:
    user_content = (
        f"BASE RESUME:\n{base_resume_text}\n\n"
        f"JOB DESCRIPTION:\n{job_description}"
    )

    if PROVIDER == "anthropic":
        response = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=2000,
            system=TAILOR_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_content}],
        )
        raw = response.content[0].text.strip()
    else:  # groq
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            max_tokens=4000,  # gpt-oss is a reasoning model; leave room for reasoning tokens
            messages=[
                {"role": "system", "content": TAILOR_SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
        )
        raw = response.choices[0].message.content.strip()

    # Defensive: strip accidental code fences
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.startswith("json"):
            raw = raw[4:]

    return json.loads(raw)


if __name__ == "__main__":
    # quick manual test
    base = open("sample_resume.txt").read()
    jd = open("sample_jd.txt").read()
    result = tailor_resume(base, jd)
    print(json.dumps(result, indent=2))
