import re
from typing import Any

SUPERLATIVE_PATTERNS = re.compile(
    r"\b(fastest|best|#1|number one|most reliable|most popular|leading|top-rated|world'?s best|highest deliverability|unmatched)\b",
    re.IGNORECASE,
)


def classify_claim_nature(claim_text: str, category: str = "") -> str:
    """
    Distinguish between:
    - SUPERLATIVE: subjective/comparative claim requiring independent evidence
    - SELF_PUBLISHED: pricing/plan terms published directly by vendor
    - FACTUAL_OBJECTIVE: verifiable product feature/limit/integration claim
    """
    if SUPERLATIVE_PATTERNS.search(claim_text or ""):
        return "SUPERLATIVE"
    if category in ("PRICING", "LIMITS", "OVERAGE"):
        return "SELF_PUBLISHED"
    return "FACTUAL_OBJECTIVE"


def verify_claim(claim_text: str, category: str, evidence_items: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Evaluate evidence for a single claim and compute the four VerityAI verification fields:
      1. verdict (SUPPORTED | CONTRADICTED | CONFLICTING | INSUFFICIENT)
      2. source_type (OFFICIAL | THIRD_PARTY | BOTH | NONE)
      3. supporting_independent_sources (int)
      4. contradicting_independent_sources (int)

    Also enforces:
    - Only verified quotes (quote_verified=True) count toward verdicts.
    - Independent source counts deduplicate by dependency_cluster_id.
    - Superlative marketing claims require independent THIRD_PARTY evidence.
    - Stale/outdated contradictions are distinguished from genuine current contradictions.
    """
    claim_nature = classify_claim_nature(claim_text, category)

    verified_evidence = [e for e in evidence_items if e.get("quote_verified")]
    supporting = [e for e in verified_evidence if e.get("stance") == "SUPPORTING"]
    contradicting = [e for e in verified_evidence if e.get("stance") == "CONTRADICTING"]

    # Determine source_type across all verified relevant evidence (supporting + contradicting)
    used_categories = {e.get("source_category") for e in (supporting + contradicting) if e.get("source_category")}
    has_official = "OFFICIAL" in used_categories
    has_third_party = "THIRD_PARTY" in used_categories

    if has_official and has_third_party:
        source_type = "BOTH"
    elif has_official:
        source_type = "OFFICIAL"
    elif has_third_party:
        source_type = "THIRD_PARTY"
    else:
        source_type = "NONE"

    # Compute independent source counts using dependency_cluster_id (fallback to source_id)
    def cluster_key(ev: dict[str, Any]) -> str:
        return ev.get("dependency_cluster_id") or ev.get("source_id") or ""

    sup_clusters = {cluster_key(e) for e in supporting if cluster_key(e)}
    con_clusters = {cluster_key(e) for e in contradicting if cluster_key(e)}

    sup_ind_count = len(sup_clusters)
    con_ind_count = len(con_clusters)

    # Freshness assessment
    all_used = supporting + contradicting
    freshness_values = {e.get("freshness_status", "UNKNOWN") for e in all_used}
    if not all_used:
        freshness_status = "UNKNOWN"
    elif freshness_values == {"CURRENT"}:
        freshness_status = "CURRENT"
    elif freshness_values == {"STALE"}:
        freshness_status = "STALE"
    elif "CURRENT" in freshness_values and "STALE" in freshness_values:
        freshness_status = "MIXED"
    else:
        freshness_status = "UNKNOWN"

    outdated_note = None
    unverified_count = len(evidence_items) - len(verified_evidence)

    # Case 1: No verified supporting or contradicting evidence
    if sup_ind_count == 0 and con_ind_count == 0:
        reason = "No verified supporting or contradicting passages were found in the saved source snapshots."
        if unverified_count > 0:
            reason += f" ({unverified_count} candidate passage(s) failed quote verification and were excluded.)"
        return {
            "claim_nature": claim_nature,
            "verdict": "INSUFFICIENT",
            "source_type": "NONE",
            "supporting_independent_sources": 0,
            "contradicting_independent_sources": 0,
            "freshness_status": "UNKNOWN",
            "outdated_vs_contradiction_note": None,
            "reasoning": reason,
            "confidence_note": "NO_VERIFIED_EVIDENCE",
        }

    # Case 2: Superlative claim backed ONLY by self-published official source
    if claim_nature == "SUPERLATIVE" and not any(e.get("source_category") == "THIRD_PARTY" for e in supporting):
        return {
            "claim_nature": claim_nature,
            "verdict": "INSUFFICIENT",
            "source_type": source_type,
            "supporting_independent_sources": sup_ind_count,
            "contradicting_independent_sources": con_ind_count,
            "freshness_status": freshness_status,
            "outdated_vs_contradiction_note": None,
            "reasoning": (
                "This claim is a subjective/superlative marketing statement. "
                "Official self-published pages alone cannot establish objective superiority; "
                "independent comparable third-party evidence is required."
            ),
            "confidence_note": "SUPERLATIVE_NEEDS_INDEPENDENT_EVIDENCE",
        }

    # Case 3: Both supporting and contradicting verified evidence exist
    if sup_ind_count > 0 and con_ind_count > 0:
        sup_current = [e for e in supporting if e.get("freshness_status") == "CURRENT"]
        sup_stale = [e for e in supporting if e.get("freshness_status") == "STALE"]
        con_current = [e for e in contradicting if e.get("freshness_status") == "CURRENT"]
        con_stale = [e for e in contradicting if e.get("freshness_status") == "STALE"]

        # Disambiguate outdated evidence vs genuine contradiction
        if sup_current and con_stale and not con_current:
            outdated_note = (
                "Outdated source discrepancy (not a current contradiction): "
                f"{len(con_stale)} contradicting passage(s) come from stale/outdated source(s), "
                f"while {len(sup_current)} supporting passage(s) are current."
            )
            return {
                "claim_nature": claim_nature,
                "verdict": "SUPPORTED",
                "source_type": source_type,
                "supporting_independent_sources": sup_ind_count,
                "contradicting_independent_sources": con_ind_count,
                "freshness_status": freshness_status,
                "outdated_vs_contradiction_note": outdated_note,
                "reasoning": (
                    f"Supported by {sup_ind_count} independent source(s) with current dates. "
                    "Contradicting evidence originates from outdated sources and was flagged rather than treated as an active conflict."
                ),
                "confidence_note": "OUTDATED_COUNTER_EVIDENCE_RESOLVED",
            }

        if con_current and sup_stale and not sup_current:
            outdated_note = (
                "Outdated source discrepancy (not a current contradiction): "
                f"{len(sup_stale)} supporting passage(s) come from stale/outdated source(s), "
                f"while {len(con_current)} contradicting passage(s) are current."
            )
            return {
                "claim_nature": claim_nature,
                "verdict": "CONTRADICTED",
                "source_type": source_type,
                "supporting_independent_sources": sup_ind_count,
                "contradicting_independent_sources": con_ind_count,
                "freshness_status": freshness_status,
                "outdated_vs_contradiction_note": outdated_note,
                "reasoning": (
                    f"Contradicted by {con_ind_count} current independent source(s). "
                    "Supporting passages come from older/stale snapshots."
                ),
                "confidence_note": "OUTDATED_SUPPORT_SUPERSEDED",
            }

        # Genuine conflict across credible sources
        return {
            "claim_nature": claim_nature,
            "verdict": "CONFLICTING",
            "source_type": source_type,
            "supporting_independent_sources": sup_ind_count,
            "contradicting_independent_sources": con_ind_count,
            "freshness_status": freshness_status,
            "outdated_vs_contradiction_note": (
                "Credible sources disagree on this claim for the same competitor context. "
                "Manual inspection of the cited quotes and dates is recommended."
            ),
            "reasoning": (
                f"CONFLICTING: {sup_ind_count} independent source(s) support this claim while "
                f"{con_ind_count} independent source(s) contradict it."
            ),
            "confidence_note": "CREDIBLE_DISAGREEMENT",
        }

    # Case 4: Only supporting evidence
    if sup_ind_count > 0 and con_ind_count == 0:
        reason = (
            f"Supported by {sup_ind_count} independent source(s) ({len(supporting)} verified quote(s)) "
            "with no unresolved contradicting evidence."
        )
        if freshness_status == "STALE":
            reason += " Note: supporting evidence comes from dated/stale sources."
        return {
            "claim_nature": claim_nature,
            "verdict": "SUPPORTED",
            "source_type": source_type,
            "supporting_independent_sources": sup_ind_count,
            "contradicting_independent_sources": 0,
            "freshness_status": freshness_status,
            "outdated_vs_contradiction_note": (
                "Supporting sources are older than the freshness threshold." if freshness_status == "STALE" else None
            ),
            "reasoning": reason,
            "confidence_note": "STALE_SUPPORT_ONLY" if freshness_status == "STALE" else "VERIFIED_SUPPORT",
        }

    # Case 5: Only contradicting evidence
    return {
        "claim_nature": claim_nature,
        "verdict": "CONTRADICTED",
        "source_type": source_type,
        "supporting_independent_sources": 0,
        "contradicting_independent_sources": con_ind_count,
        "freshness_status": freshness_status,
        "outdated_vs_contradiction_note": None,
        "reasoning": (
            f"Contradicted by {con_ind_count} independent source(s) ({len(contradicting)} verified quote(s)) "
            "with no verified supporting evidence."
        ),
        "confidence_note": "VERIFIED_CONTRADICTION",
    }
