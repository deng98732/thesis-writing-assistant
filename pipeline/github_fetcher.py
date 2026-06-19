#!/usr/bin/env python3
"""
GitHub 采集器 — 搜索论文写作相关仓库
反爬策略: UA轮换, 2s间隔, 重试3次+指数退避, 尊重60次/h限流
"""

import time
import json
import random
import logging
from pathlib import Path
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import quote

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("github-fetcher")

# Config
VAULT_BASE = Path("/mnt/c/Users/deng1/Nutstore/1/Document/Studing Note Recoding")
CONTENT_ROOT = VAULT_BASE / "20-领域" / "论文写作" / "AI工具"
OUTPUT_DIR = CONTENT_ROOT

# User-Agent pool
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

GITHUB_API = "https://api.github.com"
REQUEST_DELAY = 2  # seconds between requests
MAX_RETRIES = 3

# Search queries — thesis/academic writing
SEARCH_QUERIES = [
    "thesis template academic writing",
    "dissertation LaTeX template",
    "paper writing assistant AI",
    "academic writing tools",
    "citation manager open source",
    "论文模板",
    "毕业论文 LaTeX",
    "reference manager",
    "literature review tool",
    "thesis generator",
]


def make_request(url, retries=MAX_RETRIES):
    """Make HTTP request with retry and exponential backoff."""
    for attempt in range(retries):
        try:
            headers = {
                "User-Agent": random.choice(USER_AGENTS),
                "Accept": "application/vnd.github.v3+json",
            }
            req = Request(url, headers=headers)
            with urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode())
        except HTTPError as e:
            if e.code == 403:
                logger.warning(f"Rate limited (403) on attempt {attempt+1}")
                wait = (2 ** attempt) * 10
                logger.info(f"Waiting {wait}s...")
                time.sleep(wait)
                continue
            elif e.code == 422:
                logger.warning(f"Validation error (422): {url}")
                return None
            logger.error(f"HTTP {e.code}: {url}")
            return None
        except URLError as e:
            logger.warning(f"Network error (attempt {attempt+1}): {e}")
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
            else:
                return None
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return None
    return None


def search_github(query):
    """Search GitHub repositories."""
    url = f"{GITHUB_API}/search/repositories?q={quote(query)}&sort=stars&order=desc&per_page=10"
    logger.info(f"Searching: {query}")
    data = make_request(url)
    if not data or "items" not in data:
        return []
    return data["items"]


def sanitize_filename(name):
    """Convert repo name to safe filename."""
    safe = name.replace("/", "-").replace(" ", "-").lower()
    return "".join(c for c in safe if c.isalnum() or c in "-_.")[:64]


def repo_to_markdown(repo, query):
    """Convert GitHub API repo object to Obsidian markdown with YAML frontmatter."""
    name = repo.get("full_name", "unknown")
    desc = repo.get("description", "") or ""
    stars = repo.get("stargazers_count", 0)
    language = repo.get("language", "")
    html_url = repo.get("html_url", "")
    updated = repo.get("updated_at", "")[:10]
    topics = repo.get("topics", [])

    # Detect if related to thesis writing
    desc_lower = desc.lower() + " " + " ".join(topics).lower()
    paper_type = ""
    if any(k in desc_lower for k in ["thesis", "dissertation", "论文", "学位"]):
        paper_type = "学位论文"
    elif any(k in desc_lower for k in ["latex", "template", "模板"]):
        paper_type = "学术期刊论文"
    elif any(k in desc_lower for k in ["citation", "reference", "引用", "文献"]):
        paper_type = "学位论文"

    tags = ["GitHub", language] + topics[:3] if topics else ["GitHub", language]
    if paper_type:
        tags.append(paper_type)

    md = f"""---
title: {name} — {desc[:80]}{'...' if len(desc) > 80 else ''}
source: github
author: {name.split('/')[0]}
stars: {stars}
language: {language}
updated: {updated}
tags: {json.dumps(tags, ensure_ascii=False)}
source_url: {html_url}
paper_type: {paper_type or '学术期刊论文'}
---

# {name}

{desc}

- **Stars:** {stars}
- **Language:** {language}
- **Updated:** {updated}
- **URL:** {html_url}

> 采集自 GitHub 搜索: `{query}` | 采集时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
    return md


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    collected = set()

    # Load existing files to avoid duplicates
    for f in OUTPUT_DIR.glob("*.md"):
        collected.add(f.stem)

    new_count = 0
    for query in SEARCH_QUERIES:
        repos = search_github(query)
        if not repos:
            continue

        for repo in repos[:5]:  # Top 5 per query
            name = repo.get("full_name", "")
            fname = sanitize_filename(name)
            if fname in collected:
                continue

            md_content = repo_to_markdown(repo, query)
            filepath = OUTPUT_DIR / f"{fname}.md"
            filepath.write_text(md_content, encoding="utf-8")
            collected.add(fname)
            new_count += 1
            logger.info(f"Saved: {name} ({repo.get('stargazers_count', 0)} ★)")

        time.sleep(REQUEST_DELAY)

    logger.info(f"Done. New repositories: {new_count}")


if __name__ == "__main__":
    main()
