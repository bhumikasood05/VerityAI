import ipaddress
import re
import socket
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
BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "metadata.google.internal"}


def is_safe_ip(raw_ip: str) -> tuple[bool, Optional[str]]:
    """
    Validate an IPv4 or IPv6 address using Python's ipaddress module.
    Rejects private, loopback, link-local (including 169.254.169.254 cloud metadata),
    reserved, multicast, and unspecified addresses — including IPv4-mapped IPv6.
    """
    try:
        ip_obj = ipaddress.ip_address(raw_ip.strip("[]"))
    except ValueError:
        return False, "Invalid IP address."

    # Unwrap IPv4-mapped IPv6 addresses (e.g. ::ffff:169.254.169.254)
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        ip_obj = ip_obj.ipv4_mapped

    if (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_reserved
        or ip_obj.is_multicast
        or ip_obj.is_unspecified
    ):
        return False, f"Disallowed non-public IP address ({ip_obj})."

    return True, None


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

    host = (parsed.hostname or "").lower().rstrip(".")
    if not host:
        return False, None, None, "URL must include a valid hostname."

    if host in BLOCKED_HOSTNAMES or host.endswith(".localhost") or host.endswith(".local"):
        return False, None, None, "Local or internal hostnames are not permitted."

    # Check literal IPv4 / IPv6 addresses directly (blocks 169.254.169.254, ::1, ::ffff:127.0.0.1, etc.)
    try:
        ipaddress.ip_address(host.strip("[]"))
        is_literal_ip = True
    except ValueError:
        is_literal_ip = False

    if is_literal_ip:
        safe, err = is_safe_ip(host)
        if not safe:
            return False, None, None, err
    elif "." not in host:
        return False, None, None, "URL must include a valid domain name."

    # Normalize and strip fragment
    normalized = urlunparse((scheme, parsed.netloc.lower(), parsed.path or "/", parsed.params, parsed.query, ""))
    domain = host[4:] if host.startswith("www.") else host
    return True, normalized, domain, None


def validate_url_for_fetch(raw_url: str) -> tuple[bool, Optional[str], Optional[str]]:
    """
    Full pre-fetch SSRF guard:
    1. Performs syntactic URL and literal-IP validation via validate_url().
    2. Resolves DNS for the hostname and checks EVERY resolved IPv4/IPv6 address
       with is_safe_ip() to block DNS rebinding and internal DNS aliases.
    Returns (is_safe, normalized_url, error_message).
    """
    valid, normalized, _domain, err = validate_url(raw_url)
    if not valid or not normalized:
        return False, None, err or "Invalid URL."

    parsed = urlparse(normalized)
    host = (parsed.hostname or "").lower().rstrip(".")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    # Literal IP already validated by validate_url()
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True, normalized, None
    except ValueError:
        pass

    try:
        addr_info = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror:
        return False, None, f"Could not resolve hostname '{host}'."

    if not addr_info:
        return False, None, f"Hostname '{host}' did not resolve to any IP address."

    for _family, _type, _proto, _canonname, sockaddr in addr_info:
        resolved_ip = sockaddr[0]
        safe, ip_err = is_safe_ip(resolved_ip)
        if not safe:
            return False, None, f"Blocked unsafe resolved IP for '{host}': {ip_err}"

    return True, normalized, None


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
    safe, _norm, _err = validate_url_for_fetch(robots_url)
    if not safe:
        return False
    try:
        resp = await client.get(robots_url, timeout=6.0, follow_redirects=False)
        if resp.status_code != 200:
            return True
        rp = RobotFileParser()
        rp.parse(resp.text.splitlines())
        return rp.can_fetch(settings.USER_AGENT, url) or rp.can_fetch("*", url)
    except Exception:
        # Fail open on transient robots fetch timeout so research remains resilient,
        # while still honoring explicit Disallow rules when reachable.
        return True
