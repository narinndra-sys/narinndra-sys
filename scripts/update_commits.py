import json
import os
import re
import urllib.error
import urllib.request

USER = os.environ.get("GH_USER", "narinndra-sys")
TOKEN = os.environ.get("GITHUB_TOKEN")
LIMIT = 6
REPO_LIMIT = 8
BOT_MESSAGES = {"chore: update latest commits"}


def github_get(url: str):
    """Fetch and decode JSON from a GitHub REST API endpoint."""
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "readme-updater",
        },
    )
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def fetch_latest_commits(user: str, limit: int) -> list[str]:
    """Collect the most recent non-bot commit lines across a user's public repos."""
    repos = github_get(
        f"https://api.github.com/users/{user}/repos?type=owner&sort=pushed&direction=desc&per_page={REPO_LIMIT}"
    )
    collected: list[tuple[str, str]] = []

    for repo in repos:
        if repo.get("private") or repo.get("size", 0) == 0:
            continue
        full_name = repo["full_name"]
        short_name = repo["name"]
        try:
            commits = github_get(
                f"https://api.github.com/repos/{full_name}/commits?per_page={limit}"
            )
        except urllib.error.HTTPError:
            continue

        for c in commits:
            author = c.get("author") or {}
            commit_meta = c.get("commit") or {}
            committer_meta = commit_meta.get("committer") or {}
            if author.get("login") == "github-actions[bot]" or committer_meta.get("name") == "github-actions[bot]":
                continue

            msg = (commit_meta.get("message") or "").splitlines()[0][:60].strip()
            if not msg or msg in BOT_MESSAGES:
                continue

            date = committer_meta.get("date") or (commit_meta.get("author") or {}).get("date") or ""
            collected.append((date, f"{short_name}: {msg}"))

    collected.sort(key=lambda item: item[0], reverse=True)
    return [line for _, line in collected[:limit]]


def update_readme(lines: list[str], readme_path: str = "README.md") -> None:
    """Replace the COMMITS block in README.md with formatted commit lines."""
    block = (
        "```text\n$ git log --oneline\n"
        + "\n".join(lines or ["(no public commits yet)"])
        + "\n```"
    )
    with open(readme_path, encoding="utf-8") as f:
        text = f.read()

    new_text = re.sub(
        r"<!--COMMITS:START-->.*?<!--COMMITS:END-->",
        f"<!--COMMITS:START-->\n{block}\n<!--COMMITS:END-->",
        text,
        flags=re.S,
    )
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(new_text)


if __name__ == "__main__":
    commit_lines = fetch_latest_commits(USER, LIMIT)
    update_readme(commit_lines)
