import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime.now(IST)
DATE_STR = NOW.strftime("%Y-%m-%d")
TIME_STR = NOW.strftime("%Y-%m-%d %H:%M IST")
HEADERS = {"User-Agent": "DailyPublicDigest/1.0 (https://github.com)"}


def fetch_json(url, extra_headers=None):
    req_headers = dict(HEADERS)
    if extra_headers:
        req_headers.update(extra_headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_hacker_news(limit=5):
    try:
        ids = fetch_json("https://hacker-news.firebaseio.com/v0/topstories.json")[:limit]
        lines = []
        for item_id in ids:
            item = fetch_json(f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json")
            title = item.get("title", "Untitled")
            url = item.get("url") or f"https://news.ycombinator.com/item?id={item_id}"
            score = item.get("score", 0)
            lines.append(f"- [{title}]({url}) ({score} points)")
        return "\n".join(lines)
    except Exception as e:
        return f"- Could not fetch Hacker News today ({e})"


def get_rising_repos(limit=5):
    try:
        week_ago = (NOW - timedelta(days=7)).strftime("%Y-%m-%d")
        url = (
            f"https://api.github.com/search/repositories"
            f"?q=created:>={week_ago}&sort=stars&order=desc&per_page={limit}"
        )
        headers = {"Accept": "application/vnd.github+json"}
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = fetch_json(url, extra_headers=headers)
        lines = []
        for repo in data.get("items", []):
            name = repo["full_name"]
            html_url = repo["html_url"]
            stars = repo["stargazers_count"]
            desc = (repo.get("description") or "No description").replace("\n", " ")
            lines.append(f"- [{name}]({html_url}) (⭐ {stars}) — {desc}")
        return "\n".join(lines)
    except Exception as e:
        return f"- Could not fetch rising repositories today ({e})"


def get_on_this_day(limit=3):
    try:
        url = (
            f"https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/"
            f"{NOW.month:02d}/{NOW.day:02d}"
        )
        data = fetch_json(url)
        lines = []
        for event in data.get("selected", [])[:limit]:
            year = event.get("year", "")
            text = event.get("text", "").replace("\n", " ")
            lines.append(f"- **{year}:** {text}")
        return "\n".join(lines)
    except Exception as e:
        return f"- Could not fetch historical events today ({e})"


def main():
    digest = f"""# Daily Public Digest — {DATE_STR}

_Updated: {TIME_STR}_

## Top Tech Stories (Hacker News)
{get_hacker_news()}

## Rising Open-Source Projects (Past 7 Days)
{get_rising_repos()}

## On This Day in History (Wikipedia)
{get_on_this_day()}
"""
    os.makedirs("archive", exist_ok=True)
    with open(f"archive/{DATE_STR}.md", "w", encoding="utf-8") as f:
        f.write(digest)

    with open("README.md", "w", encoding="utf-8") as f:
        f.write(digest + "\n---\nBrowse past entries in the [`archive/`](./archive) folder.\n")


if __name__ == "__main__":
    main()
