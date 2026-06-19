#!/usr/bin/env python3
"""
B站采集器 — 搜索论文写作相关视频
反爬策略: curl子进程 (绕过TLS指纹), UA轮换, 3s间隔
"""

import time
import json
import random
import logging
import subprocess
import urllib.parse
from pathlib import Path
from datetime import datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("bilibili-fetcher")

VAULT_BASE = Path("/mnt/c/Users/deng1/Nutstore/1/Document/Studing Note Recoding")
VAULT_DIR = VAULT_BASE / "20-领域" / "论文写作" / "写作技巧"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
]

BILIBILI_SEARCH_API = "https://api.bilibili.com/x/web-interface/search/type"
REQUEST_DELAY = 3
MAX_RETRIES = 3

SEARCH_KEYWORDS = [
    "AI写论文",
    "论文写作技巧",
    "毕业论文攻略",
    "文献综述怎么写",
    "学术裁缝",
    "论文降重",
    "硕士论文写作",
    "LaTeX论文模板",
    "开题报告",
    "论文答辩",
]


def make_request(url, retries=MAX_RETRIES):
    """HTTP request via curl (bypasses Python TLS fingerprint blocking)."""
    ua = random.choice(USER_AGENTS)
    for attempt in range(retries):
        try:
            result = subprocess.run(
                [
                    "curl", "-s", "--connect-timeout", "15", "--max-time", "20",
                    "-H", f"User-Agent: {ua}",
                    "-H", "Accept: application/json, text/plain, */*",
                    "-H", "Accept-Language: zh-CN,zh;q=0.9,en;q=0.8",
                    "-H", "Origin: https://www.bilibili.com",
                    "-H", "Referer: https://www.bilibili.com/",
                    "-H", "Cookie: buvid3=auto-generated",
                    url,
                ],
                capture_output=True,
                timeout=25,
            )
            stdout = result.stdout.decode("utf-8", errors="replace")
            if not stdout.strip():
                logger.warning(f"Empty response (attempt {attempt+1})")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)
                continue
            data = json.loads(stdout)
            if data.get("code") == -412:
                logger.warning("B站反爬拦截 (-412), waiting 30s...")
                time.sleep(30)
                continue
            return data
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON (attempt {attempt+1}), first 200 chars: {stdout[:200]}")
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
        except subprocess.TimeoutExpired:
            logger.warning(f"Timeout (attempt {attempt+1})")
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
        except Exception as e:
            logger.warning(f"Error (attempt {attempt+1}): {e}")
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
    return None


def search_bilibili(keyword, page=1):
    """Search B站 videos."""
    params = {
        "search_type": "video",
        "keyword": keyword,
        "page": page,
        "order": "click",
    }
    encoded_params = urllib.parse.urlencode(params)
    url = f"{BILIBILI_SEARCH_API}?{encoded_params}"
    logger.info(f"Searching B站: {keyword} (page {page})")
    data = make_request(url)
    if not data or data.get("code") != 0:
        logger.warning(f"API error: {data.get('message', 'unknown') if data else 'no response'}")
        return []
    return data.get("data", {}).get("result", [])


def sanitize_filename(bvid):
    """Use BVID as filename."""
    return f"BV-{bvid}"


def video_to_markdown(video, keyword):
    """Convert B站 video to local_vault markdown."""
    import re as _re
    title = video.get("title", "")
    title = _re.sub(r'<[^>]+>', '', title)
    author = video.get("author", "")
    bvid = video.get("bvid", "")
    play = video.get("play", 0)
    raw_duration = video.get("duration", "")
    # Convert seconds to MM:SS or H:MM:SS
    try:
        secs = int(raw_duration) if raw_duration else 0
        if secs >= 3600:
            duration = f"{secs//3600}:{(secs%3600)//60:02d}:{secs%60:02d}"
        else:
            duration = f"{secs//60}:{secs%60:02d}"
    except (ValueError, TypeError):
        duration = str(raw_duration) if raw_duration else ""
    pubdate_ts = video.get("pubdate", 0)
    pubdate = datetime.fromtimestamp(pubdate_ts).strftime("%Y-%m-%d") if pubdate_ts else ""
    description = video.get("description", "")[:300]
    pic_url = video.get("pic", "")
    tag_list = video.get("tag", "").split(",") if video.get("tag") else []

    # Detect paper type
    paper_type = ""
    title_lower = title.lower()
    if any(k in title_lower for k in ["硕士", "博士", "学位", "dissertation", "phd"]):
        paper_type = "学位论文"
    elif any(k in title_lower for k in ["本科", "毕业", "学士"]):
        paper_type = "本科毕业论文"
    elif any(k in title_lower for k in ["竞赛", "比赛"]):
        paper_type = "竞赛论文"
    else:
        paper_type = "学术期刊论文"

    tags = ["B站", "视频教程"] + tag_list[:3]

    md = f"""---
title: {title}
source: bilibili
author: {author}
views: {play}
bvid: {bvid}
duration: "{duration}"
pubdate: {pubdate}
source_url: https://www.bilibili.com/video/{bvid}
cover_url: {f"https:{pic_url}" if pic_url and pic_url.startswith("//") else pic_url}
tags: {json.dumps(tags, ensure_ascii=False)}
paper_type: {paper_type}
category: video
---

# {title}

**UP主:** {author} | **播放:** {play:,} | **时长:** {duration} | **发布:** {pubdate}

{description}

🔗 [在B站观看](https://www.bilibili.com/video/{bvid})

> 采集自 B站搜索: `{keyword}` | 采集时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
    return md


def main():
    VAULT_DIR.mkdir(parents=True, exist_ok=True)
    collected = set()
    for f in VAULT_DIR.glob("*.md"):
        collected.add(f.stem)

    new_count = 0
    for keyword in SEARCH_KEYWORDS:
        videos = search_bilibili(keyword)
        if not videos:
            continue

        for video in videos[:5]:
            bvid = video.get("bvid", "")
            fname = sanitize_filename(bvid)
            if fname in collected:
                continue

            md = video_to_markdown(video, keyword)
            filepath = VAULT_DIR / f"{fname}.md"
            filepath.write_text(md, encoding="utf-8")
            collected.add(fname)
            new_count += 1
            logger.info(f"Saved: {video.get('title','')[:50]} ({video.get('play',0):,} 👁)")

        time.sleep(REQUEST_DELAY)

    logger.info(f"Done. New videos: {new_count}")


if __name__ == "__main__":
    main()
