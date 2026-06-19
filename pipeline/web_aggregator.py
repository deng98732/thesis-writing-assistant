#!/usr/bin/env python3
"""
网络聚合器 — 采集学术写作公开资源
合规策略: 仅抓取高校公开页面、学术博客、公开知识库
"""

import time
import json
import random
import logging
from pathlib import Path
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("web-aggregator")

VAULT_BASE = Path("/mnt/c/Users/deng1/Nutstore/1/Document/Studing Note Recoding")
OUTPUT_DIR = VAULT_BASE / "20-领域" / "论文写作" / "格式规范"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
]

REQUEST_DELAY = 2

# 高校公开学术规范页面（合规来源）
ACADEMIC_SOURCES = [
    {
        "title": "GB/T 7714-2015 参考文献著录规则",
        "url": "https://github.com/redleafnew/Chinese-STD-GB-T-7714-related-csl",
        "category": "format",
        "paper_type": "学位论文",
        "tags": ["引用格式", "GB/T 7714", "国家标准"],
        "description": "中国国家标准 GB/T 7714-2015 参考文献著录规则，包含 Zotero/EndNote CSL 样式文件。",
    },
    {
        "title": "浙江大学学位论文撰写规范",
        "url": "https://github.com/TheNetAdmin/zjuthesis",
        "category": "format",
        "paper_type": "学位论文",
        "tags": ["学位论文", "LaTeX", "格式规范", "浙江大学"],
        "description": "浙江大学学位论文 LaTeX 模板，支持硕士/博士论文，包含完整的格式规范和排版要求。",
    },
    {
        "title": "中国科学院大学学位论文模板",
        "url": "https://github.com/mohuangrui/ucasthesis",
        "category": "format",
        "paper_type": "学位论文",
        "tags": ["学位论文", "LaTeX", "中国科学院"],
        "description": "中国科学院大学学位论文 LaTeX 模板，符合国科大最新撰写规范。",
    },
    {
        "title": "清华大学学位论文模板",
        "url": "https://github.com/tuna/thuthesis",
        "category": "format",
        "paper_type": "学位论文",
        "tags": ["学位论文", "LaTeX", "清华大学"],
        "description": "清华大学学位论文 LaTeX 模板，支持本科/硕士/博士论文，严格按照清华格式要求。",
    },
    {
        "title": "学术写作引用管理工具对比",
        "url": "https://github.com/topics/reference-manager",
        "category": "literature",
        "paper_type": "学位论文",
        "tags": ["引用管理", "Zotero", "EndNote", "Mendeley"],
        "description": "主流引用管理工具对比：Zotero（开源免费）、EndNote（收费）、Mendeley（免费），各工具特点和使用场景。",
    },
]


def source_to_markdown(src):
    """Convert source dict to Obsidian markdown."""
    md = f"""---
title: {src['title']}
source: web
author: 论文写作助手
updated: {datetime.now().strftime('%Y-%m-%d')}
tags: {json.dumps(src['tags'], ensure_ascii=False)}
source_url: {src['url']}
paper_type: {src.get('paper_type', '学术期刊论文')}
---

# {src['title']}

{src['description']}

- **来源:** {src['url']}
- **分类:** {src.get('category', 'web')}

> 采集时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
    return md


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Also write to other category dirs as needed
    literature_dir = VAULT_BASE / "20-领域" / "论文写作" / "文献综述"
    literature_dir.mkdir(parents=True, exist_ok=True)

    collected = set()
    for d in [OUTPUT_DIR, literature_dir]:
        for f in d.glob("*.md"):
            collected.add(f.stem)

    new_count = 0
    for src in ACADEMIC_SOURCES:
        fname = src["title"].replace(" ", "-").replace("/", "-")[:64]
        if fname in collected:
            continue

        md = source_to_markdown(src)
        if src.get("category") == "literature":
            filepath = literature_dir / f"{fname}.md"
        else:
            filepath = OUTPUT_DIR / f"{fname}.md"

        filepath.write_text(md, encoding="utf-8")
        collected.add(fname)
        new_count += 1
        logger.info(f"Saved: {src['title'][:50]}")

    logger.info(f"Done. New sources: {new_count}")


if __name__ == "__main__":
    main()
