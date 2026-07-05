#!/usr/bin/env python3
"""
paper_scout.py — keyword-driven paper radar for the morning brief.

Deterministic, dependency-free (stdlib only, same as morning_brief.py). Pulls
recent preprints from arXiv (and optionally bioRxiv), scores them against the
keywords in papers.config.json, and writes the top matches to paper-radar.md so
voice-mode Claude can summarise them in one breath without any tool calls.

  python3 paper_scout.py            # uses papers.config.json
  python3 paper_scout.py --json     # machine-readable output on stdout

Scoring is intentionally simple and legible: each keyword that appears in the
abstract scores 1, in the title scores 2. A configured author match adds 3.
Papers below min_score (or not matching any 'must' term, if set) are dropped.
This is a first-pass filter, not a recommender; the paper-scout AGENT does the
judgement call about what is actually worth Alex's attention.
"""

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
RADAR_FILE = HERE / "paper-radar.md"
CONFIG_FILE = HERE / "papers.config.json"
EXAMPLE_CONFIG = HERE / "papers.config.example.json"

ARXIV_API = "http://export.arxiv.org/api/query"
BIORXIV_API = "https://api.biorxiv.org/details/biorxiv"
ATOM = "{http://www.w3.org/2005/Atom}"


def load_config() -> dict:
    path = CONFIG_FILE if CONFIG_FILE.exists() else EXAMPLE_CONFIG
    if not path.exists():
        sys.stderr.write("paper_scout: no papers.config.json found\n")
        return {}
    cfg = json.loads(path.read_text())
    cfg.setdefault("keywords", [])
    cfg.setdefault("must", [])
    cfg.setdefault("authors", [])
    cfg.setdefault("categories", ["q-bio.NC"])
    cfg.setdefault("max_age_days", 7)
    cfg.setdefault("max_results", 60)
    cfg.setdefault("top_n", 8)
    cfg.setdefault("min_score", 2)
    cfg.setdefault("sources", {"arxiv": True, "biorxiv": False})
    return cfg


def fetch(url: str, timeout: int = 20) -> bytes:
    req = Request(url, headers={"User-Agent": "paper-scout/1.0 (personal research radar)"})
    with urlopen(req, timeout=timeout) as r:
        return r.read()


# --- arXiv ------------------------------------------------------------------

def fetch_arxiv(cfg: dict) -> list[dict]:
    cats = cfg["categories"] or []
    cat_q = " OR ".join(f"cat:{c}" for c in cats) if cats else "all:*"
    query = f"({cat_q})"
    url = (
        f"{ARXIV_API}?search_query={quote_plus(query)}"
        f"&start=0&max_results={int(cfg['max_results'])}"
        f"&sortBy=submittedDate&sortOrder=descending"
    )
    try:
        raw = fetch(url)
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(f"paper_scout: arxiv fetch failed: {e}\n")
        return []
    root = ET.fromstring(raw)
    out = []
    for e in root.findall(f"{ATOM}entry"):
        title = (e.findtext(f"{ATOM}title") or "").strip().replace("\n", " ")
        summary = (e.findtext(f"{ATOM}summary") or "").strip().replace("\n", " ")
        published = e.findtext(f"{ATOM}published") or ""
        link = ""
        for l in e.findall(f"{ATOM}link"):
            if l.get("rel") == "alternate":
                link = l.get("href", "")
        authors = [a.findtext(f"{ATOM}name") or "" for a in e.findall(f"{ATOM}author")]
        out.append({
            "title": title,
            "abstract": summary,
            "authors": authors,
            "published": published[:10],
            "url": link,
            "source": "arXiv",
        })
    return out


# --- bioRxiv ----------------------------------------------------------------

def fetch_biorxiv(cfg: dict) -> list[dict]:
    end = datetime.now(timezone.utc).date()
    start = end - timedelta(days=int(cfg["max_age_days"]))
    url = f"{BIORXIV_API}/{start.isoformat()}/{end.isoformat()}/0/json"
    try:
        data = json.loads(fetch(url))
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(f"paper_scout: biorxiv fetch failed: {e}\n")
        return []
    out = []
    for c in data.get("collection", []):
        out.append({
            "title": (c.get("title") or "").strip(),
            "abstract": (c.get("abstract") or "").strip(),
            "authors": [a.strip() for a in (c.get("authors") or "").split(";") if a.strip()],
            "published": c.get("date", ""),
            "url": f"https://doi.org/{c.get('doi')}" if c.get("doi") else "",
            "source": "bioRxiv",
        })
    return out


# --- scoring ----------------------------------------------------------------

def within_age(pub: str, max_age_days: int) -> bool:
    try:
        d = datetime.strptime(pub[:10], "%Y-%m-%d").date()
    except Exception:  # noqa: BLE001
        return True  # keep if unparseable rather than silently drop
    return (datetime.now(timezone.utc).date() - d).days <= max_age_days


def score_paper(p: dict, cfg: dict) -> tuple[int, list[str]]:
    title = p["title"].lower()
    abstract = p["abstract"].lower()
    hits: list[str] = []
    score = 0
    for kw in cfg["keywords"]:
        k = kw.lower()
        if k in title:
            score += 2
            hits.append(kw)
        elif k in abstract:
            score += 1
            hits.append(kw)
    author_blob = " ".join(p["authors"]).lower()
    for a in cfg["authors"]:
        if a.lower() in author_blob:
            score += 3
            hits.append(f"author:{a}")
    return score, hits


def passes_must(p: dict, cfg: dict) -> bool:
    must = cfg.get("must") or []
    if not must:
        return True
    blob = (p["title"] + " " + p["abstract"]).lower()
    return any(m.lower() in blob for m in must)


def rank(papers: list[dict], cfg: dict) -> list[dict]:
    seen: set[str] = set()
    scored = []
    for p in papers:
        if not within_age(p["published"], cfg["max_age_days"]):
            continue
        if not passes_must(p, cfg):
            continue
        key = re.sub(r"\W+", "", p["title"].lower())[:80]
        if key in seen:
            continue
        seen.add(key)
        s, hits = score_paper(p, cfg)
        if s < cfg["min_score"]:
            continue
        p = dict(p, score=s, hits=sorted(set(hits)))
        scored.append(p)
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[: cfg["top_n"]]


# --- output -----------------------------------------------------------------

def render_md(picks: list[dict], cfg: dict) -> str:
    today = datetime.now().strftime("%Y-%m-%d")
    lines = [f"# Paper radar — {today}", ""]
    if not picks:
        lines.append("No new preprints crossed the keyword threshold in the window.")
        return "\n".join(lines) + "\n"
    lines.append(f"{len(picks)} papers matched (last {cfg['max_age_days']} days):")
    lines.append("")
    for i, p in enumerate(picks, 1):
        auth = ", ".join(p["authors"][:3]) + (" et al." if len(p["authors"]) > 3 else "")
        lines.append(f"## {i}. {p['title']}")
        lines.append(f"*{auth}* — {p['source']} — {p['published']} — score {p['score']}")
        lines.append(f"Matched: {', '.join(p['hits'])}")
        lines.append("")
        lines.append(p["abstract"][:600].strip() + ("…" if len(p["abstract"]) > 600 else ""))
        lines.append("")
        if p["url"]:
            lines.append(p["url"])
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    cfg = load_config()
    if not cfg:
        return 1
    papers: list[dict] = []
    if cfg["sources"].get("arxiv", True):
        papers += fetch_arxiv(cfg)
    if cfg["sources"].get("biorxiv", False):
        papers += fetch_biorxiv(cfg)
    picks = rank(papers, cfg)

    if "--json" in sys.argv:
        print(json.dumps(picks, indent=2))
        return 0

    md = render_md(picks, cfg)
    RADAR_FILE.write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
