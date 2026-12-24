import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from bs4 import BeautifulSoup
from app.config import settings

DATE_PATTERNS = [
    re.compile(r"\b(202[0-9]-\d{2}-\d{2})\b"),
    re.compile(
        r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+202[0-9])\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+202[0-9])\b", re.IGNORECASE),
]

MONTH_MAP = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def compute_sha256(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8", errors="ignore")).hexdigest()


def parse_date_string(raw: Optional[str]) -> Optional[str]:
    """Normalize a date string into ISO YYYY-MM-DD format if parseable."""
    if not raw:
        return None
    raw = raw.strip()
    m_iso = re.search(r"(202[0-9])-(\d{2})-(\d{2})", raw)
    if m_iso:
        try:
            dt = datetime(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            pass

    m_mdy = re.search(r"([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(202[0-9])", raw)
    if m_mdy:
        mon = MONTH_MAP.get(m_mdy.group(1).lower())
        if mon:
            try:
                dt = datetime(int(m_mdy.group(3)), mon, int(m_mdy.group(2)))
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                pass

    m_dmy = re.search(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?\s+(202[0-9])", raw)
    if m_dmy:
        mon = MONTH_MAP.get(m_dmy.group(2).lower())
        if mon:
            try:
                dt = datetime(int(m_dmy.group(3)), mon, int(m_dmy.group(1)))
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                pass

    return None


def classify_freshness(published_at: Optional[str], retrieved_at: Optional[datetime] = None) -> str:
    """Classify source freshness based on published/updated date."""
    if not published_at:
        return "UNKNOWN"
    iso = parse_date_string(published_at)
    if not iso:
        return "UNKNOWN"
    try:
        pub_dt = datetime.strptime(iso, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        ref_dt = retrieved_at or datetime.now(timezone.utc)
        age_days = (ref_dt - pub_dt).days
        return "STALE" if age_days > settings.FRESHNESS_STALE_DAYS else "CURRENT"
    except Exception:
        return "UNKNOWN"


def extract_metadata_and_text(html: str, fallback_title: str = "Untitled Page") -> dict:
    """Parse HTML to extract title, canonical URL, publisher, published date, clean text, and passages."""
    soup = BeautifulSoup(html, "lxml")

    # Canonical URL
    canonical_tag = soup.find("link", rel=lambda v: v and "canonical" in v)
    canonical_url = canonical_tag.get("href") if canonical_tag else None

    # Title
    title = fallback_title
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        title = og_title["content"].strip()

    # Publisher
    publisher = None
    og_site = soup.find("meta", property="og:site_name")
    if og_site and og_site.get("content"):
        publisher = og_site["content"].strip()

    # Published / modified date
    published_at = None
    date_meta_keys = [
        ("property", "article:modified_time"),
        ("property", "article:published_time"),
        ("property", "og:updated_time"),
        ("name", "last-modified"),
        ("name", "date"),
        ("name", "pubdate"),
        ("itemprop", "dateModified"),
        ("itemprop", "datePublished"),
    ]
    for attr, key in date_meta_keys:
        tag = soup.find("meta", attrs={attr: key})
        if tag and tag.get("content"):
            parsed = parse_date_string(tag["content"])
            if parsed:
                published_at = parsed
                break

    if not published_at:
        time_tag = soup.find("time", attrs={"datetime": True})
        if time_tag:
            published_at = parse_date_string(time_tag["datetime"])

    # Remove noise elements
    for tag in soup(["script", "style", "noscript", "svg", "iframe"]):
        tag.decompose()

    # Extract readable text preserving sentence/block separation
    blocks: list[str] = []
    for elem in soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "td", "th", "div"]):
        # Avoid duplicating huge container divs
        if elem.name == "div" and elem.find(["p", "li", "h1", "h2", "h3", "table", "div"]):
            continue
        txt = re.sub(r"\s+", " ", elem.get_text(" ", strip=True)).strip()
        if len(txt) >= 18:
            blocks.append(txt)

    # Deduplicate consecutive identical blocks
    deduped_blocks: list[str] = []
    seen_recent = set()
    for b in blocks:
        key = b.lower()
        if key not in seen_recent:
            deduped_blocks.append(b)
            seen_recent.add(key)

    clean_text = "\n".join(deduped_blocks)
    if not clean_text:
        clean_text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip()

    # Fallback date detection inside visible text
    if not published_at:
        for pat in DATE_PATTERNS:
            m = pat.search(clean_text[:5000])
            if m:
                parsed = parse_date_string(m.group(1))
                if parsed:
                    published_at = parsed
                    break

    passages = [b for b in deduped_blocks if 25 <= len(b) <= 500][:60]

    return {
        "title": title[:500],
        "canonical_url": canonical_url,
        "publisher": publisher,
        "published_at": published_at,
        "clean_text": clean_text,
        "passages": passages,
    }


def save_snapshot_files(run_id: str, source_id: str, raw_html: str, clean_text: str) -> tuple[str, str, str]:
    """Save HTML and extracted text snapshots to disk and return (html_path, text_path, content_hash)."""
    run_dir = Path(settings.SNAPSHOT_DIR) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    html_path = run_dir / f"{source_id}.html"
    text_path = run_dir / f"{source_id}.txt"

    html_path.write_text(raw_html or "", encoding="utf-8", errors="replace")
    text_path.write_text(clean_text or "", encoding="utf-8", errors="replace")

    content_hash = compute_sha256(clean_text or raw_html or "")
    return str(html_path), str(text_path), content_hash


def read_snapshot_text(text_path: Optional[str]) -> str:
    if not text_path:
        return ""
    p = Path(text_path)
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8", errors="replace")
