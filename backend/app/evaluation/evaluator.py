import json
import uuid
from pathlib import Path
from app.services.evidence_matcher import verify_quote_exists
from app.services.source_dedup import cluster_dependent_sources
from app.services.verification_engine import verify_claim
from app.services.snapshot_store import compute_sha256

DATASET_PATH = Path(__file__).parent / "benchmark_dataset.json"


def run_benchmark_evaluation() -> dict:
    """Run VerityAI verification pipeline against the gold-labeled benchmark dataset."""
    cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

    verdict_correct = 0
    dedup_correct = 0
    quote_checks_passed = 0
    quote_checks_total = 0
    freshness_cases_total = 0
    freshness_cases_passed = 0

    verdicts = ["SUPPORTED", "CONTRADICTED", "CONFLICTING", "INSUFFICIENT"]
    confusion: dict[str, dict[str, int]] = {v: {"tp": 0, "fp": 0, "fn": 0} for v in verdicts}
    case_results: list[dict] = []

    for case in cases:
        sources = []
        for s in case["sources"]:
            src = dict(s)
            src["content_hash"] = compute_sha256(src.get("clean_text", ""))
            sources.append(src)

        cluster_dependent_sources(sources)
        src_map = {s["id"]: s for s in sources}

        verified_evidence_items = []
        case_quotes_ok = True
        for ev in case["candidate_evidence"]:
            src = src_map[ev["source_id"]]
            is_verified, method, _ = verify_quote_exists(ev["quote"], src.get("clean_text", ""))
            quote_checks_total += 1
            # For eval_03 (fabricated quote), passing means rejecting it
            if "fabricated" in case["name"].lower():
                if not is_verified:
                    quote_checks_passed += 1
                else:
                    case_quotes_ok = False
            else:
                if is_verified:
                    quote_checks_passed += 1
                else:
                    case_quotes_ok = False

            verified_evidence_items.append(
                {
                    "source_id": src["id"],
                    "source_category": src["source_category"],
                    "dependency_cluster_id": src.get("dependency_cluster_id"),
                    "is_independent_primary": src.get("is_independent_primary", True),
                    "freshness_status": src.get("freshness_status", "UNKNOWN"),
                    "stance": ev["stance"],
                    "quote": ev["quote"],
                    "quote_verified": is_verified,
                    "quote_match_method": method,
                }
            )

        res = verify_claim(case["claim_text"], case["category"], verified_evidence_items)
        pred_v = res["verdict"]
        exp_v = case["expected_verdict"]

        is_verdict_ok = pred_v == exp_v
        if is_verdict_ok:
            verdict_correct += 1
            confusion[exp_v]["tp"] += 1
        else:
            confusion[exp_v]["fn"] += 1
            confusion[pred_v]["fp"] += 1

        is_dedup_ok = (
            res["supporting_independent_sources"] == case["expected_sup_ind"]
            and res["contradicting_independent_sources"] == case["expected_con_ind"]
        )
        if is_dedup_ok:
            dedup_correct += 1

        if case.get("expects_freshness_note"):
            freshness_cases_total += 1
            if res.get("outdated_vs_contradiction_note"):
                freshness_cases_passed += 1

        case_results.append(
            {
                "id": case["id"],
                "name": case["name"],
                "expected_verdict": exp_v,
                "predicted_verdict": pred_v,
                "verdict_match": is_verdict_ok,
                "expected_source_type": case["expected_source_type"],
                "predicted_source_type": res["source_type"],
                "expected_counts": f"+{case['expected_sup_ind']} / -{case['expected_con_ind']}",
                "predicted_counts": f"+{res['supporting_independent_sources']} / -{res['contradicting_independent_sources']}",
                "dedup_match": is_dedup_ok,
                "quotes_check_ok": case_quotes_ok,
                "reasoning": res["reasoning"],
            }
        )

    per_verdict_metrics = {}
    for v in verdicts:
        tp = confusion[v]["tp"]
        fp = confusion[v]["fp"]
        fn = confusion[v]["fn"]
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        per_verdict_metrics[v] = {
            "precision": round(prec, 3),
            "recall": round(rec, 3),
            "tp": tp,
            "fp": fp,
            "fn": fn,
        }

    total = len(cases)

    # Compute an honest, fair "Basic Unverified Workflow" baseline on the exact same 8 cases:
    # - Accepts every candidate quote as valid without verifying it exists in the snapshot
    # - Treats every source URL as independent (no content/ownership deduplication)
    # - Treats any supporting evidence as SUPPORTED (no superlative guard)
    # - Treats simultaneous supporting + contradicting evidence as CONFLICTING (no freshness check)
    baseline_verdict_correct = 0
    baseline_dedup_correct = 0
    baseline_quote_checks_passed = 0
    baseline_quote_checks_total = 0
    baseline_freshness_correct = 0
    for case in cases:
        sup_raw = sum(1 for e in case["candidate_evidence"] if e["stance"] == "SUPPORTING")
        con_raw = sum(1 for e in case["candidate_evidence"] if e["stance"] == "CONTRADICTING")
        if sup_raw > 0 and con_raw > 0:
            base_v = "CONFLICTING"
        elif sup_raw > 0:
            base_v = "SUPPORTED"
        elif con_raw > 0:
            base_v = "CONTRADICTED"
        else:
            base_v = "INSUFFICIENT"

        if base_v == case["expected_verdict"]:
            baseline_verdict_correct += 1
        if sup_raw == case["expected_sup_ind"] and con_raw == case["expected_con_ind"]:
            baseline_dedup_correct += 1

        # Fair per-quote scoring: baseline accepts every candidate quote blindly.
        # On real quotes present in the snapshot it matches; on fabricated quotes it fails.
        for _ev in case["candidate_evidence"]:
            baseline_quote_checks_total += 1
            if "fabricated" not in case["name"].lower():
                baseline_quote_checks_passed += 1

    baseline_metrics = {
        "verdict_accuracy": round(baseline_verdict_correct / max(1, total), 3),
        "quote_verification_rate": round(
            baseline_quote_checks_passed / max(1, baseline_quote_checks_total), 3
        ),
        "dedup_accuracy": round(baseline_dedup_correct / max(1, total), 3),
        "freshness_disambiguation_rate": round(baseline_freshness_correct / max(1, freshness_cases_total), 3)
        if freshness_cases_total
        else 1.0,
    }
    per_verdict_metrics["_baseline_comparison"] = baseline_metrics

    return {
        "id": f"eval_{uuid.uuid4().hex[:8]}",
        "total_cases": total,
        "verdict_accuracy": round(verdict_correct / max(1, total), 3),
        "quote_verification_rate": round(quote_checks_passed / max(1, quote_checks_total), 3),
        "dedup_accuracy": round(dedup_correct / max(1, total), 3),
        "freshness_disambiguation_rate": round(
            freshness_cases_passed / max(1, freshness_cases_total), 3
        ) if freshness_cases_total else 1.0,
        "per_verdict_metrics": per_verdict_metrics,
        "case_results": case_results,
    }
