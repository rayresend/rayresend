import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path

README_PATH = Path("README.md")
START_MARKER = "<!--START_REPOS-->"
END_MARKER = "<!--END_REPOS-->"


def fetch_recent_repos(username: str, limit: int = 4) -> list[dict]:
    url = f"https://api.github.com/users/{username}/repos?sort=pushed&direction=desc&per_page=15"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{username}-profile-updater",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        repos = json.loads(resp.read().decode("utf-8"))

    filtered = [
        r for r in repos
        if not r.get("fork")
        and not r.get("archived")
        and not r.get("private")
        and r["name"].lower() != username.lower()
    ]
    return filtered[:limit]


def format_table(repos: list[dict]) -> str:
    lines = [
        "| Repositório | Descrição | Linguagem | Atualizado em |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for r in repos:
        name = r["name"]
        url = r["html_url"]
        desc = (r.get("description") or "Sem descrição.").replace("\n", " ").replace("|", "\\|").strip()
        lang = f"`{r['language']}`" if r.get("language") else "—"
        pushed = datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00")).strftime("%d/%m/%Y")
        lines.append(f"| **[{name}]({url})** | {desc} | {lang} | {pushed} |")
    return "\n".join(lines)


def main() -> None:
    username = os.getenv("GITHUB_USER", "rayresend")
    repos = fetch_recent_repos(username)
    if not repos:
        return

    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise ValueError(f"Marcadores {START_MARKER} / {END_MARKER} não encontrados em {README_PATH}.")

    replacement = f"{START_MARKER}\n{format_table(repos)}\n{END_MARKER}"
    updated = pattern.sub(lambda _: replacement, content, count=1)

    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()