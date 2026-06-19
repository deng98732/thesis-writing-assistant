#!/usr/bin/env python3
"""
Thesis Writing Assistant — FastAPI Backend
古罗马学术殿堂 · 论文写作助手
Reads Obsidian vault markdown files, serves REST API for Roman-themed frontend.

Security: CORS whitelist, input validation, localhost-only binding.
"""

import os
import re
import time
import logging
from collections import defaultdict
from pathlib import Path
from datetime import datetime
from typing import Optional

import yaml
from fastapi import FastAPI, Query, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("thesis-writing-assistant")

# --- Config ---
PROJECT_DIR = Path(__file__).parent
STATIC_DIR = PROJECT_DIR / "static"

# Primary: local copy (works in sandbox). Fallback: Obsidian vault.
_LOCAL_VAULT = PROJECT_DIR / "local_vault"
if _LOCAL_VAULT.exists():
    CONTENT_ROOT = _LOCAL_VAULT
else:
    VAULT_BASE = Path("/mnt/c/Users/deng1/Nutstore/1/Document/Studing Note Recoding")
    CONTENT_ROOT = VAULT_BASE / "20-领域" / "论文写作"

CATEGORY_MAP = {
    "writing": "写作技巧",
    "literature": "文献综述",
    "ai-tools": "AI工具",
    "format": "格式规范",
    "ethics": "学术伦理",
    "cases": "实战案例",
    "daily": "每日热点",
    "video": "视频教程",
}

REVERSE_CATEGORY_MAP = {v: k for k, v in CATEGORY_MAP.items()}

# --- Security: CORS whitelist ---
ALLOWED_ORIGINS = [
    "http://localhost:8790",
    "http://127.0.0.1:8790",
    "http://localhost:8791",
    "http://127.0.0.1:8791",
    "http://localhost:8792",
    "http://127.0.0.1:8792",
    "http://localhost:8793",
    "http://127.0.0.1:8793",
]

app = FastAPI(title="Thesis Writing Assistant", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# In-memory cache
_entries_cache: list = []
_cache_time: float = 0
CACHE_TTL = 300  # 5 minutes


# --- Security: Input validation ---
SAFE_ID_PATTERN = re.compile(r"^[\w\-]+$")


def validate_entry_id(entry_id: str) -> bool:
    """Validate entry_id contains only safe characters (alphanumeric, underscore, hyphen)."""
    return bool(SAFE_ID_PATTERN.match(entry_id)) and len(entry_id) <= 128


def parse_frontmatter(filepath: Path) -> Optional[dict]:
    """Parse YAML frontmatter from a markdown file. Returns (meta, body)."""
    try:
        text = filepath.read_text(encoding="utf-8")
    except Exception as e:
        logger.warning(f"Cannot read {filepath}: {e}")
        return None

    if not text.startswith("---"):
        return {"_body": text, "_file": str(filepath.relative_to(CONTENT_ROOT))}

    parts = text.split("---", 2)
    if len(parts) < 3:
        return {"_body": text, "_file": str(filepath.relative_to(CONTENT_ROOT))}

    try:
        meta = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        meta = {}

    meta["_body"] = parts[2].strip()
    meta["_file"] = str(filepath.relative_to(CONTENT_ROOT))
    return meta


def scan_vault(force: bool = False) -> list:
    """Scan Obsidian vault for 论文写作 content. Cached for 5 minutes."""
    global _entries_cache, _cache_time

    now = time.time()
    if not force and _entries_cache and (now - _cache_time) < CACHE_TTL:
        return _entries_cache

    entries = []
    if not CONTENT_ROOT.exists():
        logger.warning(f"Content root not found: {CONTENT_ROOT}")
        _entries_cache = entries
        _cache_time = now
        return entries

    for md_file in CONTENT_ROOT.rglob("*.md"):
        meta = parse_frontmatter(md_file)
        if meta is None:
            continue

        parent_dir = md_file.parent.name
        category = REVERSE_CATEGORY_MAP.get(parent_dir, "daily")

        entry = {
            "id": md_file.stem,
            "title": meta.get("title", md_file.stem),
            "category": category,
            "source": meta.get("source", "web"),
            "author": meta.get("author", ""),
            "stars": meta.get("stars", 0),
            "views": meta.get("views", 0),
            "language": meta.get("language", ""),
            "updated": str(meta.get("updated", "")),
            "pubdate": str(meta.get("pubdate", "")),
            "tags": meta.get("tags", []),
            "source_url": meta.get("source_url", ""),
            "paper_type": meta.get("paper_type", ""),
            "summary": (meta.get("_body", "")[:300] + "..." if len(meta.get("_body", "")) > 300 else meta.get("_body", "")),
            "body": meta.get("_body", ""),
            "file": meta.get("_file", ""),
            "duration": meta.get("duration", ""),
            "bvid": meta.get("bvid", ""),
            "cover_url": meta.get("cover_url", ""),
        }
        entries.append(entry)

    entries.sort(key=lambda e: str(e.get("updated") or e.get("pubdate") or ""), reverse=True)

    _entries_cache = entries
    _cache_time = now
    logger.info(f"Scanned {len(entries)} entries from vault")
    return entries


# --- Query expansion: academic domain ---
QUERY_EXPANSIONS = {
    "论文": ["毕业论文", "学位论文", "学术论文", "期刊论文", "thesis", "dissertation", "paper"],
    "文献": ["文献综述", "参考文献", "引用", "citation", "bibliography", "reference"],
    "查重": ["降重", "抄袭", "学术不端", "plagiarism", "重复率", "检测"],
    "盲审": ["匿名评审", "外审", "peer review", "评审"],
    "答辩": ["毕业答辩", "开题答辩", "defense", "presentation"],
    "开题": ["开题报告", "proposal", "选题", "课题"],
    "格式": ["排版", "模板", "LaTeX", "Word", "APA", "MLA", "GB/T 7714"],
    "写作": ["撰写", "编写", "write", "draft", "compose"],
    "AI": ["人工智能", "大模型", "LLM", "GPT", "Claude", "ChatGPT", "AI辅助"],
    "学术": ["academic", "scholarly", "research", "科研"],
    "综述": ["review", "survey", "文献回顾", "研究现状"],
    "博士": ["PhD", "博士论文", "doctoral", "博士研究生"],
    "硕士": ["Master", "硕士论文", "研究生", "硕士研究生"],
    "本科": ["学士", "bachelor", "undergraduate", "本科论文"],
    "竞赛": ["比赛", "competition", "挑战杯", "大创"],
}


def _tokenize(text: str) -> list:
    """Simple tokenization for Chinese + English text."""
    tokens = re.findall(r"[\w]+", text.lower())
    chinese_chars = re.findall(r"[\u4e00-\u9fff]", text.lower())
    bigrams = ["".join(chinese_chars[i : i + 2]) for i in range(len(chinese_chars) - 1)]
    return tokens + bigrams


def _expand_query(query: str) -> list:
    """Expand query with related academic terms."""
    terms = [query.lower()]
    for key, expansions in QUERY_EXPANSIONS.items():
        if key.lower() in query.lower():
            terms.extend(expansions)
    return list(set(terms))


def search_entries(query: str, entries: list, category: Optional[str] = None) -> list:
    """Semantic-aware full-text search with TF-IDF scoring and query expansion."""
    query_terms = _expand_query(query)

    doc_tokens = []
    doc_freq = defaultdict(int)
    for e in entries:
        title_tokens = _tokenize(e.get("title", ""))
        tag_tokens = []
        for t in e.get("tags", []):
            tag_tokens.extend(_tokenize(t))
        body_tokens = _tokenize(e.get("body", ""))
        all_tokens = title_tokens + tag_tokens + body_tokens
        unique = set(all_tokens)
        doc_tokens.append(unique)
        for tok in unique:
            doc_freq[tok] = doc_freq.get(tok, 0) + 1

    N = len(entries)
    results = []
    for i, e in enumerate(entries):
        if category and e["category"] != category:
            continue

        score = 0.0
        title_lower = e["title"].lower()
        body_lower = e.get("body", "").lower()
        tags_lower = [t.lower() for t in e.get("tags", [])]

        for term in query_terms:
            df = doc_freq.get(term, 1)
            idf = 1.0 + (N / df) ** 0.5 if df > 0 else 1.0

            tf_title = title_lower.count(term) / max(len(title_lower), 1) * 100
            score += tf_title * idf * 10

            tag_match = sum(1 for t in tags_lower if term in t)
            if tag_match > 0:
                score += tag_match * idf * 5

            tf_body = body_lower.count(term) / max(len(body_lower), 1) * 100
            score += tf_body * idf * 1

            if term in title_lower:
                score += 15
            if any(term in t for t in tags_lower):
                score += 8

        if score > 0.5:
            e_copy = dict(e)
            e_copy["_score"] = round(score, 1)
            results.append(e_copy)

    results.sort(key=lambda x: x["_score"], reverse=True)
    return results


# --- API Routes ---

@app.get("/api/health")
async def health_check():
    """Health endpoint: returns subsystem statuses."""
    vault_ok = CONTENT_ROOT.exists()
    if vault_ok:
        try:
            md_count = len(list(CONTENT_ROOT.rglob("*.md")))
        except Exception:
            md_count = -1
    else:
        md_count = 0

    # Check each category dir
    categories_status = {}
    for cat_dir_name in CATEGORY_MAP.values():
        cat_path = CONTENT_ROOT / cat_dir_name
        if cat_path.exists():
            try:
                cat_count = len(list(cat_path.glob("*.md")))
                categories_status[cat_dir_name] = f"ok ({cat_count})"
            except Exception:
                categories_status[cat_dir_name] = "error"
        else:
            categories_status[cat_dir_name] = "missing"

    return {
        "status": "healthy" if vault_ok else "degraded",
        "vault": "ok" if vault_ok else "not_found",
        "vault_accessible": vault_ok,
        "total_entries": len(scan_vault()),
        "categories": categories_status,
        "timestamp": datetime.now().isoformat(),
        "message": "Senatus Populusque Romanus — 元老院与罗马人民" if vault_ok else "图书馆暂时闭馆",
    }


@app.get("/api/entries")
async def get_entries(
    category: Optional[str] = Query(None, description="writing | literature | ai-tools | format | ethics | cases | daily | video"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    sort: str = Query("date", description="date | stars | views"),
    paper_type: Optional[str] = Query(None, description="Filter by paper type"),
):
    entries = scan_vault()
    if category:
        entries = [e for e in entries if e["category"] == category]
    if paper_type:
        entries = [e for e in entries if e.get("paper_type") == paper_type]

    # Shallow copy to avoid mutating _entries_cache
    entries = list(entries)
    if sort == "stars":
        entries.sort(key=lambda e: e.get("stars", 0), reverse=True)
    elif sort == "views":
        entries.sort(key=lambda e: e.get("views", 0), reverse=True)

    total = len(entries)
    start = (page - 1) * limit
    end = start + limit

    return {
        "entries": entries[start:end],
        "total": total,
        "page": page,
        "pages": max(1, (total + limit - 1) // limit),
    }


@app.get("/api/entries/{entry_id}")
async def get_entry(entry_id: str):
    """Get a single entry by ID. Security: validated with regex."""
    if not validate_entry_id(entry_id):
        raise HTTPException(status_code=400, detail="Invalid entry_id format")

    entries = scan_vault()
    for e in entries:
        if e["id"] == entry_id:
            return e
    raise HTTPException(status_code=404, detail="Entry not found")


@app.get("/api/search")
async def search(
    q: str = Query(..., min_length=1, max_length=200),
    category: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=50),
):
    """Search entries. Security: query limited to 200 chars."""
    entries = scan_vault()
    results = search_entries(q, entries, category)
    return {
        "query": q,
        "results": results[:limit],
        "total": len(results),
    }


@app.get("/api/stats")
async def get_stats():
    entries = scan_vault()
    categories = {}
    for e in entries:
        cat = e["category"]
        if cat not in categories:
            categories[cat] = 0
        categories[cat] += 1

    last_update = datetime.now().strftime("%Y-%m-%d %H:%M")
    if entries:
        newest = max(
            entries,
            key=lambda e: str(e.get("updated") or e.get("pubdate") or "1970-01-01"),
        )
        last_update = str(newest.get("updated") or newest.get("pubdate") or last_update)

    github_entries = [e for e in entries if e["source"] == "github"]
    top_github = sorted(github_entries, key=lambda e: e.get("stars", 0), reverse=True)[:5]

    bilibili_entries = [e for e in entries if e["source"] == "bilibili"]
    top_bilibili = sorted(bilibili_entries, key=lambda e: e.get("views", 0), reverse=True)[:5]

    return {
        "total_entries": len(entries),
        "categories": categories,
        "last_update": last_update,
        "top_github": [{"title": e["title"], "stars": e["stars"], "id": e["id"]} for e in top_github],
        "top_bilibili": [{"title": e["title"], "views": e["views"], "id": e["id"]} for e in top_bilibili],
    }


# --- Writing Guide ---
WRITING_GUIDE = {
    "title": "学术写作指南 · Ars Scribendi",
    "subtitle": "从选题到答辩的完整论文写作路线图",
    "stages": [
        {
            "name": "选题",
            "icon": "🏛️",
            "latin": "Inventio",
            "tips": [
                "从导师研究方向、课程兴趣、社会热点三线交叉锁定选题",
                "搜索近3年核心期刊同主题论文，确认研究空白",
                "选题公式：研究对象 + 研究问题 + 研究方法",
            ],
            "ai_prompts": [
                "我是一名{学科}专业的{学历}生，对{方向}感兴趣，请帮我生成5个可行的论文选题，每个选题说明研究价值和可行性。",
                "请分析这个选题的创新性和可行性，并指出可能的研究难点：{选题}",
            ],
        },
        {
            "name": "文献综述",
            "icon": "📚",
            "latin": "Bibliotheca",
            "tips": [
                "用布尔运算符组合关键词检索：AND/OR/NOT",
                "按时间线+主题矩阵整理文献，标注每篇的贡献与不足",
                "综述不是罗列，是对话——你要指出前人研究的gap",
            ],
            "ai_prompts": [
                "请帮我总结以下5篇论文的核心观点、方法和贡献，整理成对比表格：{论文列表}",
                "我研究{主题}，请帮我设计文献检索策略，包括数据库推荐、关键词组合、筛选标准。",
                "这是我写的文献综述初稿，请帮我检查逻辑是否连贯、是否有遗漏重要文献：{初稿}",
            ],
        },
        {
            "name": "方法论",
            "icon": "🔬",
            "latin": "Methodus",
            "tips": [
                "定量研究：明确样本量、数据来源、统计方法",
                "定性研究：说明案例选择标准、编码过程、可信度保证",
                "混合方法：说明定量和定性的先后顺序及整合方式",
            ],
            "ai_prompts": [
                "我的研究问题是{RQ}，请推荐合适的研究方法并说明理由。",
                "请帮我检查方法论部分的完整性：{方法论草稿}",
            ],
        },
        {
            "name": "写作",
            "icon": "✍️",
            "latin": "Scriptio",
            "tips": [
                "IMRaD结构：Introduction → Methods → Results → Discussion",
                "先用AI生成大纲和段落骨架，再人工填充和精修",
                "每段一个中心句，段落间用过渡句连接",
            ],
            "ai_prompts": [
                "请根据以下要点，生成论文{章节}的大纲：{要点}",
                "请将这段文字润色得更学术化，保持原意不变：{原文}",
                "请帮我写一段关于{主题}的文献综述过渡段落，承上启下。",
            ],
        },
        {
            "name": "修改",
            "icon": "🔨",
            "latin": "Emendatio",
            "tips": [
                "修改三遍：第一遍改结构（逻辑流），第二遍改表达（学术化），第三遍改细节（格式/引用）",
                "降重 ≠ 同义词替换，要改变句式结构和表达角度",
                "打印出来读一遍，会发现屏幕上看不到的问题",
            ],
            "ai_prompts": [
                "请分析这篇论文的逻辑结构，指出哪些章节需要调整顺序或补充内容：{论文}",
                "请用学术语言改写这段文字，降低与原文的文本相似度但保持学术含义：{原文}",
            ],
        },
        {
            "name": "答辩",
            "icon": "🎤",
            "latin": "Defensio",
            "tips": [
                "准备10-15分钟的PPT，重点讲「为什么做」「怎么做的」「发现了什么」",
                "预判10个可能被问到的问题并准备答案",
                "答辩不是考试，是学术交流——展现你对研究的深度理解",
            ],
            "ai_prompts": [
                "根据我的论文摘要，预测答辩委员会可能提出的10个问题：{摘要}",
                "请帮我写一段3分钟的论文陈述稿，突出创新点和贡献：{论文要点}",
            ],
        },
    ],
    "ethics": {
        "do": [
            "用AI生成论文大纲和结构框架",
            "用AI辅助文献检索和整理",
            "用AI润色语法、优化表达",
            "用AI生成图表和可视化",
            "用AI检查引用格式是否规范",
            "在论文中明确标注AI辅助的部分",
        ],
        "dont": [
            "直接提交AI生成的全文而不做人工修改",
            "用AI伪造实验数据或分析结果",
            "用AI生成虚假引用文献",
            "将AI生成内容伪称自己的原创思想",
            "用AI规避查重检测（属于学术欺诈）",
        ],
        "grey_area": [
            "用AI深度改写他人论文段落 —— 建议标注原始出处",
            "AI生成图表但不说明生成方式 —— 建议注明工具和prompt",
            "用AI翻译外文文献后作为自己的综述 —— 建议标注原文来源",
            "AI撰写初稿、人工修改后提交 —— 建议在致谢中说明",
        ],
    },
}


@app.get("/api/writing-guide")
async def get_writing_guide():
    """Return the structured writing guide."""
    return WRITING_GUIDE


@app.get("/api/ethics")
async def get_ethics():
    """Return academic ethics guidelines."""
    return {
        "title": "学术伦理指南 · Ethica Academica",
        "subtitle": "AI时代的学术诚信边界",
        "checklist": [
            {"id": "c1", "question": "我是否用AI生成了论文的核心论点？", "risk": "medium", "guidance": "核心论点应来自你的独立研究，AI只能辅助拓展思路"},
            {"id": "c2", "question": "我是否直接复制了AI生成的文字？", "risk": "high", "guidance": "AI生成文字需要经过你的理解和改写才能使用"},
            {"id": "c3", "question": "我引用的文献是否真实存在？", "risk": "high", "guidance": "AI可能生成虚假引用，每条引用都必须在数据库中核实"},
            {"id": "c4", "question": "我的实验数据是否真实？", "risk": "critical", "guidance": "伪造实验数据是最严重的学术不端，AI不能替代真实研究"},
            {"id": "c5", "question": "我是否标注了AI辅助的部分？", "risk": "medium", "guidance": "多数期刊要求披露AI使用情况，建议在致谢或方法中说明"},
            {"id": "c6", "question": "我的查重率是否合理？", "risk": "low", "guidance": "合理的查重率因学科而异，一般<15%为安全线，但低查重不等于高质量"},
        ],
        "do": WRITING_GUIDE["ethics"]["do"],
        "dont": WRITING_GUIDE["ethics"]["dont"],
        "grey_area": WRITING_GUIDE["ethics"]["grey_area"],
    }


# --- Prompt Templates ---
PROMPT_TEMPLATES = [
    {"id": "outline", "category": "论文大纲", "title": "论文大纲生成", "prompt": "我是一名{专业}专业的{学历}生，论文题目是「{题目}」。请帮我生成一个详细的论文大纲，包括每个章节的标题和3-5个要点。结构要求：摘要→引言→文献综述→方法论→结果分析→讨论→结论。", "tags": ["大纲", "结构"]},
    {"id": "expand", "category": "段落扩展", "title": "段落扩展与润色", "prompt": "请根据以下要点，扩展成一段300-500字的学术段落，要求：使用正式的学术语言、包含必要的引用、逻辑清晰。\n\n要点：{要点}", "tags": ["写作", "润色"]},
    {"id": "lit-review", "category": "文献综述", "title": "文献综述辅助", "prompt": "以下是关于「{主题}」的5篇核心文献。请帮我梳理这些文献的主要观点、研究方法和贡献，总结出该领域的研究脉络和存在的空白。\n\n{文献内容}", "tags": ["综述", "文献"]},
    {"id": "abstract", "category": "摘要生成", "title": "摘要生成", "prompt": "请根据以下论文内容，生成一个200-300字的结构化摘要，包括：研究背景、研究目的、研究方法、主要发现、研究意义。\n\n论文内容：{内容}", "tags": ["摘要", "写作"]},
    {"id": "paraphrase", "category": "降重改写", "title": "学术降重改写 ⚠️", "prompt": "❗ 伦理提醒：本模板仅用于改善表达清晰度，不得用于掩盖抄袭。改写后须重新引用原始来源。\n\n请用不同的句式和表达方式改写以下学术段落，保持原意的同时降低文本相似度。改写要求：改变句子结构（主动↔被动）、使用同义词替换、调整表达角度。\n\n原文：{原文}", "tags": ["降重", "改写", "⚠️伦理"]},
    {"id": "translate", "category": "学术翻译", "title": "中英学术翻译", "prompt": "请将以下中文学术段落翻译成地道的英文学术写作风格，注意：保持学术严谨性、使用领域标准术语、符合英文写作习惯。\n\n中文：{中文}", "tags": ["翻译", "英文"]},
    {"id": "proposal", "category": "开题报告", "title": "开题报告生成", "prompt": "请根据以下信息，帮我撰写一份开题报告框架：\n- 研究方向：{方向}\n- 导师：{导师}\n- 拟解决的关键问题：{问题}\n\n需要包含：选题背景、国内外研究现状、研究内容与方法、创新点、进度安排。", "tags": ["开题", "proposal"]},
    {"id": "defense-qa", "category": "答辩准备", "title": "答辩问题预判", "prompt": "根据以下论文摘要，请预测答辩委员会最可能问的10个问题，并为每个问题提供回答要点。\n\n论文摘要：{摘要}", "tags": ["答辩", "defense"]},
]


@app.get("/api/prompts")
async def get_prompts(category: Optional[str] = Query(None)):
    """Return prompt templates, optionally filtered by category."""
    if category:
        return [p for p in PROMPT_TEMPLATES if p["category"] == category]
    return PROMPT_TEMPLATES


@app.post("/api/refresh")
async def refresh_cache():
    scan_vault(force=True)
    return {"status": "ok", "message": "Cache refreshed"}


# Static files (must be last)
@app.get("/favicon.ico")
async def favicon():
    from fastapi.responses import Response
    return Response(content=b"", media_type="image/x-icon")

if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "8791")), log_level="info")
