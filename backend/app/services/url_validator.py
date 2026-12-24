import re
from typing import Optional
from urllib.parse import urlparse, urlunparse
from urllib.robotparser import RobotFileParser
import httpx
from app.config import settings

# Initial website directory for convenience suggestions ONLY.
# NOTE: No prices, plans, or product features are hardcoded anywhere.
KNOWN_EMAIL_MARKETING_DOMAINS: dict[str, str] = {
    "mailchimp": "https://mailchimp.com",
    "brevo": "https://www.brevo.com",
    "sendinblue": "https://www.brevo.com",
    "mailerlite": "https://www.mailerlite.com",
    "klaviyo": "https://www.klaviyo.com",
    "convertkit": "https://kit.com",
    "kit": "https://kit.com",
    "activecampaign": "https://www.activecampaign.com",
    "constant contact": "https://www.constantcontact.com",
    "getresponse": "https://www.getresponse.com",
    "aweber": "https://www.aweber.com",
    "campaign monitor": "https://www.campaignmonitor.com",
    "drip": "https://www.drip.com",
    "omnisend": "https://www.omnisend.com",
    "hubspot": "https://www.hubspot.com",
    "moosend": "https://moosend.com",
    "beehiiv": "https://www.beehiiv.com",
    "substack": "https://substack.com",
    "sendgrid": "https://sendgrid.com",
    "postmark": "https://postmarkapp.com",
    "zoho campaigns": "https://www.zoho.com/campaigns/",
}

BLOCKED_SCHEMES = {"javascript", "data", "file", "ftp", "mailto"}
PRIVATE_HOST_PATTERN = re.compile(
    r"^(localhost|127\.\d+\.\d+\.\d+|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|::1|0\.0\.0\.0)$",
    re.IGNORECASE,
)


def extract_domain(url: str) -> str:
    parsed = urlparse(url if "://" in url else f"https://{url}")
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def validate_url(raw_url: str) -> tuple[bool, Optional[str], Optional[str], Optional[str]]:
    """Return (is_valid, normalized_url, domain, error_message)."""
    if not raw_url or not raw_url.strip():
        return False, None, None, "URL cannot be empty."

    cleaned = raw_url.strip()
    if "://" not in cleaned:
        cleaned = f"https://{cleaned}"

    try:
        parsed = urlparse(cleaned)
    except Exception:
        return False, None, None, "Malformed URL syntax."

    scheme = parsed.scheme.lower()
    if scheme in BLOCKED_SCHEMES or scheme not in ("http", "https"):
        return False, None, None, f"Unsupported URL scheme '{scheme}'. Use http or https."

    host = (parsed.hostname or "").lower()
    if not host or "." not in host:
        return False, None, None, "URL must include a valid domain name."

    if PRIVATE_HOST_PATTERN.match(host):
        return False, None, None, "Local or private network addresses are not permitted."

    # Normalize scheme to https if missing or standard; drop fragment
    normalized = urlunparse((scheme, parsed.netloc.lower(), parsed.path or "/", parsed.params, parsed.query, ""))
    domain = host[4:] if host.startswith("www.") else host
    return True, normalized, domain, None


def suggest_official_url(company_name: str) -> dict:
    """Suggest an official website URL for a given email marketing competitor name."""
    key = re.sub(r"\s+", " ", company_name.strip().lower())
    if not key:
        return {
            "name": company_name,
            "suggested_url": None,
            "domain": None,
            "is_valid_url": False,
            "validation_error": "Company name is required.",
            "confidence": "LOW",
        }

    # Exact match in convenience directory
    if key in KNOWN_EMAIL_MARKETING_DOMAINS:
        url = KNOWN_EMAIL_MARKETING_DOMAINS[key]
        valid, norm, domain, err = validate_url(url)
        return {
            "name": company_name.strip(),
            "suggested_url": norm,
            "domain": domain,
            "is_valid_url": valid,
            "validation_error": err,
            "confidence": "HIGH",
        }

    # Partial match
    for known_key, url in KNOWN_EMAIL_MARKETING_DOMAINS.items():
        if known_key in key or key in known_key:
            valid, norm, domain, err = validate_url(url)
            return {
                "name": company_name.strip(),
                "suggested_url": norm,
                "domain": domain,
                "is_valid_url": valid,
                "validation_error": err,
                "confidence": "MEDIUM",
            }

    # Heuristic fallback suggestion requiring explicit user confirmation
    slug = re.sub(r"[^a-z0-9]", "", key)
    guess = f"https://www.{slug}.com" if slug else None
    if guess:
        valid, norm, domain, err = validate_url(guess)
        return {
            "name": company_name.strip(),
            "suggested_url": norm,
            "domain": domain,
            "is_valid_url": valid,
            "validation_error": err,
            "confidence": "LOW",
        }

    return {
        "name": company_name.strip(),
        "suggested_url": None,
        "domain": None,
        "is_valid_url": False,
        "validation_error": "Could not suggest a website URL.",
        "confidence": "LOW",
    }


async def check_robots_allowed(url: str, client: httpx.AsyncClient) -> bool:
    """Check whether robots.txt permits fetching the target URL."""
    if not settings.RESPECT_ROBOTS_TXT:
        return True
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        resp = await client.get(robots_url, timeout=6.0)
        if resp.status_code != 200:
            return True
        rp = RobotFileParser()
        rp.parse(resp.text.splitlines())
        return rp.can_fetch(settings.USER_AGENT, url) or rp.can_fetch("*", url)
    except Exception:
        # Fail open on transient robots fetch timeout so research remains resilient,
        # while still honoring explicit Disallow rules when reachable.
        return True
