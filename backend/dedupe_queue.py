import json, sys

path = sys.argv[1] if len(sys.argv) > 1 else "jobs_queue.json"
with open(path) as f:
    jobs = json.load(f)

seen = set()
deduped = []
for job in jobs:
    if job["url"] not in seen:
        seen.add(job["url"])
        deduped.append(job)

print(f"{len(jobs)} -> {len(deduped)} after removing duplicates")
with open(path, "w") as f:
    json.dump(deduped, f, indent=2)
