import json
import os
import re
import urllib.request

USER = os.environ.get("GH_USER", "narinndra-sys")
LIMIT = 6

req = urllib.request.Request(
    f"https://api.github.com/users/{USER}/events/public",
    headers={"Accept": "application/vnd.github+json", "User-Agent": "readme-updater"},
)
token = os.environ.get("GITHUB_TOKEN")
if token:
    req.add_header("Authorization", f"Bearer {token}")

with urllib.request.urlopen(req) as r:
    events = json.load(r)

lines = []
for e in events:
    if e.get("type") != "PushEvent":
        continue
    repo = e["repo"]["name"].split("/")[-1]
    for c in reversed(e["payload"].get("commits", [])):
        msg = c["message"].splitlines()[0][:60]
        lines.append(f"{repo}: {msg}")
        if len(lines) >= LIMIT:
            break
    if len(lines) >= LIMIT:
        break

block = "```text\n$ git log --oneline\n" + "\n".join(lines or ["(belum ada commit publik)"]) + "\n```"

with open("README.md", encoding="utf-8") as f:
    text = f.read()

new = re.sub(
    r"<!--COMMITS:START-->.*?<!--COMMITS:END-->",
    f"<!--COMMITS:START-->\n{block}\n<!--COMMITS:END-->",
    text,
    flags=re.S,
)

with open("README.md", "w", encoding="utf-8") as f:
    f.write(new)
