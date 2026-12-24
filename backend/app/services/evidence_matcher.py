import re
from typing import Optional

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "to", "of", "in",
    "for", "on", "with", "at", "by", "from", "as", "that", "this", "it", "and",
    "or", "but", "if", "then", "than", "so", "its", "their", "our", "your", "can",
    "will", "has", "have", "had", "does", "do", "offers", "offer", "provides", "provide",
    "supports", "support", "includes", "include", "platform", "software", "email", "marketing",
}

NEGATION_WORDS = {"no ", "not ", "never ", "without ", "doesn't", "does not", "isn't", "is not", "discontinued", "removed", "unavailable", "no longer"}

PRICE_REGEX = re.compile(r"([$€£₹]\s?\d+(?:[.,]\d{1,2})?)")


def normalize_for_match(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip()).lower()


def verify_quote_exists(quote: str, snapshot_text: str) -> tuple[bool, str, Optional[int]]:
    """
    Verify that a quoted passage actually exists in the saved snapshot text.
    Returns (is_verified, match_method, char_offset).
    """
    if not quote or not snapshot_text:
        return False, "NOT_FOUND", None

    # 1. Exact substring match
    idx = snapshot_text.find(quote)
    if idx != -1:
        return True, "EXACT", idx

    # 2. Whitespace/case-normalized substring match
    norm_quote = normalize_for_match(quote)
    norm_text = normalize_for_match(snapshot_text)
    if len(norm_quote) >= 12:
        nidx = norm_text.find(norm_quote)
        if nidx != -1:
            return True, "NORMALIZED", nidx

    # 3. Try stripping surrounding quotes/ellipses
    stripped = quote.strip(" \"'“”‘’.")
    if stripped and len(stripped) >= 12:
        nidx = norm_text.find(normalize_for_match(stripped))
        if nidx != -1:
            return True, "NORMALIZED", nidx

    return False, "NOT_FOUND", None


def tokenize_keywords(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9$€£₹%]+", (text or "").lower())
    return {w for w in words if len(w) > 1 and w not in STOPWORDS}


def extract_prices(text: str) -> list[float]:
    values = []
    for m in PRICE_REGEX.findall(text or ""):
        num_str = re.sub(r"[^0-9.]", "", m.replace(",", ""))
        try:
            values.append(float(num_str))
        except ValueError:
            continue
    return values


def has_negation(text: str) -> bool:
    t = (text or "").lower()
    return any(neg in t for neg in NEGATION_WORDS)


def score_passage_relevance(claim_text: str, passage: str) -> float:
    c_tokens = tokenize_keywords(claim_text)
    p_tokens = tokenize_keywords(passage)
    if not c_tokens or not p_tokens:
        return 0.0
    overlap = len(c_tokens & p_tokens)
    base_score = overlap / len(c_tokens)
    # Bonus if both mention prices
    if extract_prices(claim_text) and extract_prices(passage):
        base_score = min(1.0, base_score + 0.15)
    return round(base_score, 3)


def assess_stance(claim_text: str, passage: str, category: str = "") -> tuple[str, str]:
    """
    Determine whether a verified passage SUPPORTS, CONTRADICTS, or is NEUTRAL to the claim.
    Returns (stance, rationale).
    """
    c_lower = claim_text.lower()
    p_lower = passage.lower()

    c_prices = extract_prices(claim_text)
    p_prices = extract_prices(passage)

    # Numeric price comparison when claim explicitly states a price
    if c_prices and p_prices:
        claim_price = c_prices[0]
        if any(abs(claim_price - pp) < 0.05 for pp in p_prices):
            return "SUPPORTING", f"Passage confirms the claimed price ({claim_price:g})."
        # Check if same plan context is mentioned with a different price
        if "free" not in p_lower or claim_price > 0:
            return "CONTRADICTING", f"Passage reports a different price ({', '.join(f'{pp:g}' for pp in p_prices[:2])}) than claimed ({claim_price:g})."

    # Negation check for feature / free-plan existence claims
    if "free plan" in c_lower or "free tier" in c_lower or "offers a free" in c_lower:
        if any(k in p_lower for k in ("no free plan", "does not offer a free", "no longer offers a free", "paid only", "free trial only")):
            return "CONTRADICTING", "Passage explicitly indicates no permanent free plan is available."
        if any(k in p_lower for k in ("free plan", "free forever", "$0", "€0", "£0", "start free", "free tier")):
            return "SUPPORTING", "Passage confirms availability of a free plan/tier."

    # Check explicit negation contradiction for other factual claims
    claim_neg = has_negation(claim_text)
    passage_neg = has_negation(passage)
    c_tokens = tokenize_keywords(claim_text)
    p_tokens = tokenize_keywords(passage)
    overlap_ratio = len(c_tokens & p_tokens) / max(1, len(c_tokens))

    if overlap_ratio >= 0.45:
        if claim_neg != passage_neg:
            return "CONTRADICTING", "Passage has opposite polarity (negation mismatch) on the same factual subject."
        return "SUPPORTING", f"Passage aligns with claim terms ({overlap_ratio:.0%} keyword overlap)."

    if overlap_ratio >= 0.28 and (category in ("PRICING", "FEATURES", "AUTOMATION", "INTEGRATIONS", "LIMITS")):
        return "NEUTRAL", "Passage is topically related but does not conclusively prove or disprove the claim."

    return "NEUTRAL", "Insufficient direct entailment between passage and claim."


def find_evidence_for_claim(
    claim_text: str,
    category: str,
    sources: list[dict],
    max_per_source: int = 2,
    min_relevance: float = 0.28,
) -> list[dict]:
    """
    Search saved source snapshots for supporting/contradicting passages and
    verify each extracted quote against the exact snapshot text.
    """
    found: list[dict] = []

    for src in sources:
        snapshot_text = src.get("clean_text", "")
        if not snapshot_text:
            continue

        # Split into candidate blocks/sentences
        passages = src.get("passages") or [
            line.strip() for line in snapshot_text.splitlines() if len(line.strip()) >= 20
        ]

        scored = []
        for p in passages:
            rel = score_passage_relevance(claim_text, p)
            if rel >= min_relevance:
                scored.append((rel, p))

        scored.sort(key=lambda x: x[0], reverse=True)

        for rel, passage in scored[:max_per_source]:
            verified, method, offset = verify_quote_exists(passage, snapshot_text)
            stance, rationale = assess_stance(claim_text, passage, category)
            if stance == "NEUTRAL" and rel < 0.4:
                continue
            found.append(
                {
                    "source_id": src["id"],
                    "source_category": src.get("source_category", "THIRD_PARTY"),
                    "dependency_cluster_id": src.get("dependency_cluster_id"),
                    "is_independent_primary": src.get("is_independent_primary", True),
                    "published_at": src.get("published_at"),
                    "freshness_status": src.get("freshness_status", "UNKNOWN"),
                    "quote": passage,
                    "quote_verified": verified,
                    "quote_match_method": method,
                    "char_offset": offset,
                    "relevance_score": rel,
                    "stance": stance,
                    "rationale": rationale,
                    "is_outdated": src.get("freshness_status") == "STALE",
                }
            )

    return found
