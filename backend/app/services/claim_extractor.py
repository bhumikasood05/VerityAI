import json
import re
from typing import Any, Optional
import httpx
from app.config import settings

PRICE_PATTERN = re.compile(r"([$€£₹]\s?\d+(?:[.,]\d{1,2})?(?:\s*(?:/|per)\s*(?:mo|month|yr|year))?)", re.IGNORECASE)
LIMIT_PATTERN = re.compile(r"\b(\d{1,3}(?:,\d{3})*|\d+\s?[kKmM])\s+(emails|subscribers|contacts|sends|monthly emails)\b", re.IGNORECASE)

INTEGRATIONS_LIST = [
    "shopify", "wordpress", "woocommerce", "salesforce", "hubspot", "zapier",
    "stripe", "canva", "squarespace", "wix", "webflow", "magento", "bigcommerce",
    "slack", "google analytics", "meta", "instagram", "facebook",
]

AUTOMATION_KEYWORDS = [
    "marketing automation", "automated workflows", "email automation",
    "welcome email", "abandoned cart", "customer journey", "drip campaign",
    "a/b testing", "behavioral targeting", "segmentation",
]


def _make_claim_dict(
    competitor_name: str,
    category: str,
    claim_text: str,
    plan_tier: Optional[str],
    country: str,
    currency: str,
    billing_cycle: str,
    contact_tier: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "competitor_name": competitor_name,
        "category": category,
        "claim_text": claim_text.strip(),
        "plan_tier": plan_tier,
        "country": country,
        "currency": currency,
        "billing_cycle": billing_cycle,
        "contact_or_sending_tier": contact_tier,
    }


def _detect_plan_tier(text: str) -> Optional[str]:
    low = text.lower()
    for name in ("free", "essentials", "standard", "premium", "starter", "business", "enterprise", "growing business", "advanced"):
        if re.search(rf"\b{re.escape(name)}\b", low):
            return name.title()
    return None


def extract_claims_deterministic(
    competitor_name: str,
    sources: list[dict[str, Any]],
    country: str,
    currency: str,
    billing_cycle: str,
    max_claims: int = 12,
) -> list[dict[str, Any]]:
    """
    Extract atomic, single-fact claims directly from fetched source passages.
    Does NOT hardcode any competitor prices or features.
    """
    claims: list[dict[str, Any]] = []
    seen_texts: set[str] = set()

    def add_claim(category: str, text: str, plan_tier: Optional[str] = None, contact_tier: Optional[str] = None):
        norm = re.sub(r"\s+", " ", text.strip().lower())
        if norm in seen_texts or len(claims) >= max_claims:
            return
        seen_texts.add(norm)
        claims.append(
            _make_claim_dict(
                competitor_name=competitor_name,
                category=category,
                claim_text=text,
                plan_tier=plan_tier,
                country=country,
                currency=currency,
                billing_cycle=billing_cycle,
                contact_tier=contact_tier,
            )
        )

    for src in sources:
        passages = src.get("passages") or []
        for p in passages:
            p_low = p.lower()
            plan = _detect_plan_tier(p)

            # 1. Free plan claim
            if any(k in p_low for k in ("free plan", "free forever", "free tier", "start for free", "$0/mo", "$0 per month", "€0")):
                add_claim("PRICING", f"{competitor_name} offers a free plan.", plan_tier="Free")

            # 2. Explicit pricing claim
            price_match = PRICE_PATTERN.search(p)
            if price_match and any(k in p_low for k in ("plan", "month", "/mo", "starter", "essentials", "standard", "premium", "pricing", "business")):
                price_str = price_match.group(1).strip()
                if not price_str.startswith(("$0", "€0", "£0")):
                    tier_label = plan or "Paid"
                    add_claim(
                        "PRICING",
                        f"{competitor_name} lists a {tier_label} plan starting at {price_str}.",
                        plan_tier=tier_label,
                    )

            # 3. Sending / contact limit claim
            limit_match = LIMIT_PATTERN.search(p)
            if limit_match:
                qty, unit = limit_match.group(1), limit_match.group(2).lower()
                add_claim(
                    "LIMITS",
                    f"{competitor_name} references a limit of {qty} {unit}.",
                    plan_tier=plan,
                    contact_tier=f"{qty} {unit}",
                )

            # 4. Automation capabilities (one claim per capability)
            for kw in AUTOMATION_KEYWORDS:
                if kw in p_low:
                    add_claim(
                        "AUTOMATION",
                        f"{competitor_name} supports {kw}.",
                        plan_tier=plan,
                    )

            # 5. Integrations (one claim per integration)
            for integ in INTEGRATIONS_LIST:
                if re.search(rf"\b{re.escape(integ)}\b", p_low):
                    add_claim(
                        "INTEGRATIONS",
                        f"{competitor_name} integrates with {integ.title()}.",
                        plan_tier=plan,
                    )

            # 6. Overage / extra charges
            if any(k in p_low for k in ("overage", "additional charge", "extra contacts", "pay-as-you-go", "add-on")):
                add_claim(
                    "OVERAGE",
                    f"{competitor_name} discloses additional charges or overage/add-on pricing.",
                    plan_tier=plan,
                )

            if len(claims) >= max_claims:
                break

    # Ensure we always record core research dimensions as explicit claims (even if insufficient evidence is found)
    # so the UI clearly surfaces gaps instead of silently omitting them.
    baseline_checks = [
        ("PRICING", f"{competitor_name} offers a free plan.", "Free"),
        ("AUTOMATION", f"{competitor_name} supports email automation.", None),
        ("INTEGRATIONS", f"{competitor_name} supports third-party integrations.", None),
    ]
    for cat, txt, tier in baseline_checks:
        if len(claims) < max_claims and not any(c["category"] == cat for c in claims):
            add_claim(cat, txt, plan_tier=tier)

    return claims


async def extract_claims_with_optional_llm(
    competitor_name: str,
    sources: list[dict[str, Any]],
    country: str,
    currency: str,
    billing_cycle: str,
    max_claims: int = 12,
) -> list[dict[str, Any]]:
    """Use OpenAI if OPENAI_API_KEY is configured, otherwise deterministic extractor."""
    if not settings.OPENAI_API_KEY or not sources:
        return extract_claims_deterministic(competitor_name, sources, country, currency, billing_cycle, max_claims)

    snippets = []
    for s in sources[:4]:
        body = (s.get("clean_text") or "")[:2500]
        snippets.append(f"SOURCE ({s['source_category']}): {s['url']}\n{body}")
    joined = "\n\n---\n\n".join(snippets)

    prompt = (
        f"Extract up to {max_claims} atomic, single-fact claims about {competitor_name} "
        f"(email marketing platform) strictly from the text below. Do NOT combine multiple facts. "
        f"Return a JSON array of objects with keys: category (PRICING|FEATURES|AUTOMATION|INTEGRATIONS|LIMITS|OVERAGE), "
        f"claim_text, plan_tier (or null), contact_or_sending_tier (or null).\n\n{joined}"
    )

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "Return only valid JSON array."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.1,
                },
            )
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                content = re.sub(r"^```(?:json)?|```$", "", content.strip(), flags=re.MULTILINE).strip()
                parsed = json.loads(content)
                if isinstance(parsed, list) and parsed:
                    out = []
                    for item in parsed[:max_claims]:
                        if item.get("claim_text"):
                            out.append(
                                _make_claim_dict(
                                    competitor_name=competitor_name,
                                    category=str(item.get("category", "FEATURES")).upper(),
                                    claim_text=str(item["claim_text"]),
                                    plan_tier=item.get("plan_tier"),
                                    country=country,
                                    currency=currency,
                                    billing_cycle=billing_cycle,
                                    contact_tier=item.get("contact_or_sending_tier"),
                                )
                            )
                    if out:
                        return out
    except Exception:
        pass

    return extract_claims_deterministic(competitor_name, sources, country, currency, billing_cycle, max_claims)
