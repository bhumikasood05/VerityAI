import re
import uuid
from typing import Any
from urllib.parse import urlparse

# Known shared media/software-review publisher ownership groups.
# Sources owned by the same parent company are NOT treated as fully independent.
PUBLISHER_OWNERSHIP_GROUPS: dict[str, str] = {
    "g2.com": "g2_group",
    "capterra.com": "gartner_digital_markets",
    "softwareadvice.com": "gartner_digital_markets",
    "getapp.com": "gartner_digital_markets",
    "gartner.com": "gartner_digital_markets",
    "pcmag.com": "ziff_davis",
    "mashable.com": "ziff_davis",
    "zdnet.com": "ziff_davis",
    "cnet.com": "ziff_davis",
    "techradar.com": "future_plc",
    "tomsguide.com": "future_plc",
    "forbes.com": "forbes_media",
    "trustradius.com": "trustradius_group",
    "hubspot.com": "hubspot_inc",
    "emailtooltester.com": "tooltester_group",
    "websiteplanet.com": "kape_group",
}


def normalize_url_key(url: str) -> str:
    parsed = urlparse(url or "")
    host = (parsed.hostname or "").lower().removeprefix("www.")
    path = parsed.path.rstrip("/").lower()
    return f"{host}{path}"


def get_ownership_group(domain: str) -> str:
    d = (domain or "").lower().removeprefix("www.")
    if d in PUBLISHER_OWNERSHIP_GROUPS:
        return PUBLISHER_OWNERSHIP_GROUPS[d]
    for known_domain, group in PUBLISHER_OWNERSHIP_GROUPS.items():
        if d.endswith(f".{known_domain}"):
            return group
    return d


def build_shingles(text: str, k: int = 5) -> set[str]:
    """Build word k-gram shingles for near-duplicate passage detection."""
    tokens = re.findall(r"[a-z0-9$%]+", (text or "").lower())
    if len(tokens) < k:
        return set(tokens)
    return {" ".join(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


def cluster_dependent_sources(sources: list[dict[str, Any]], similarity_threshold: float = 0.55) -> list[dict[str, Any]]:
    """
    Detect possibly duplicated or dependent sources using:
    1. Exact content hash match
    2. Shared canonical/original URL
    3. Substantially copied passages (5-gram shingle Jaccard similarity)
    4. Common publisher ownership group

    Updates each source dict in place with:
    - dependency_cluster_id
    - is_independent_primary
    - dependency_reason
    """
    n = len(sources)
    if n == 0:
        return sources

    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int) -> None:
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri

    reasons: dict[tuple[int, int], list[str]] = {}
    shingles = [build_shingles(s.get("clean_text", "")) for s in sources]
    url_keys = [normalize_url_key(s.get("canonical_url") or s.get("url", "")) for s in sources]
    owner_groups = [get_ownership_group(s.get("domain", "")) for s in sources]

    for i in range(n):
        for j in range(i + 1, n):
            pair_reasons: list[str] = []

            # 1. Exact content hash
            if sources[i].get("content_hash") and sources[i].get("content_hash") == sources[j].get("content_hash"):
                pair_reasons.append("Identical content hash")

            # 2. Shared canonical URL
            if url_keys[i] and url_keys[i] == url_keys[j]:
                pair_reasons.append(f"Shared original/canonical URL ({url_keys[i]})")

            # 3. Same ownership group (only cluster if different pages from same non-trivial owner group or same official domain)
            if owner_groups[i] and owner_groups[i] == owner_groups[j]:
                if sources[i].get("domain") != sources[j].get("domain"):
                    pair_reasons.append(f"Common publisher ownership ({owner_groups[i]})")
                elif sources[i].get("source_category") == "THIRD_PARTY":
                    pair_reasons.append(f"Same third-party publisher ({sources[i].get('domain')})")

            # 4. Substantial passage copying (Jaccard similarity)
            sim = jaccard_similarity(shingles[i], shingles[j])
            if sim >= similarity_threshold:
                pair_reasons.append(f"Substantially copied text ({sim:.0%} shingle overlap)")

            if pair_reasons:
                union(i, j)
                reasons[(i, j)] = pair_reasons

    # Assign cluster IDs and pick primary representative
    clusters: dict[int, list[int]] = {}
    for i in range(n):
        root = find(i)
        clusters.setdefault(root, []).append(i)

    for root, members in clusters.items():
        cluster_id = f"clu_{uuid.uuid4().hex[:8]}"
        # Prefer OFFICIAL source, then longest text as primary
        primary_idx = sorted(
            members,
            key=lambda idx: (
                0 if sources[idx].get("source_category") == "OFFICIAL" else 1,
                -len(sources[idx].get("clean_text", "")),
            ),
        )[0]

        for idx in members:
            sources[idx]["dependency_cluster_id"] = cluster_id
            if idx == primary_idx:
                sources[idx]["is_independent_primary"] = True
                if len(members) > 1:
                    sources[idx]["dependency_reason"] = f"Primary source in cluster of {len(members)} related pages"
                else:
                    sources[idx]["dependency_reason"] = None
            else:
                sources[idx]["is_independent_primary"] = False
                # Find specific reason linking idx to primary or cluster
                collected = []
                for (a, b), r_list in reasons.items():
                    if idx in (a, b) and (a in members and b in members):
                        collected.extend(r_list)
                unique_reasons = list(dict.fromkeys(collected))
                sources[idx]["dependency_reason"] = "; ".join(unique_reasons) if unique_reasons else "Related to primary source"

    return sources
