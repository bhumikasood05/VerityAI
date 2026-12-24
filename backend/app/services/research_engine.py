import asyncio
import re
from typing import Any, Optional
from urllib.parse import urljoin, urlparse
import httpx
from bs4 import BeautifulSoup
from app.config import settings
from app.services.url_validator import check_robots_allowed, extract_domain, validate_url_for_fetch

COMMON_OFFICIAL_PATHS = [
    "",
    "/pricing",
    "/pricing/",
    "/features",
    "/integrations",
    "/email-automation",
    "/marketing-automation",
]


async def search_web(query: str, max_results: int = 5) -> list[dict[str, str]]:
    """
    Search the web for independent/official URLs.
    Priority: Tavily API -> Serper API -> DuckDuckGo HTML endpoint.
    """
    # 1. Tavily API
    if settings.TAVILY_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": settings.TAVILY_API_KEY,
                        "query": query,
                        "max_results": max_results,
                        "search_depth": "basic",
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return [
                        {"url": r.get("url", ""), "title": r.get("title", "")}
                        for r in data.get("results", [])
                        if r.get("url")
                    ]
        except Exception:
            pass

    # 2. Serper API
    if settings.SERPER_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(
                    "https://google.serper.dev/search",
                    headers={"X-API-KEY": settings.SERPER_API_KEY},
                    json={"q": query, "num": max_results},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return [
                        {"url": r.get("link", ""), "title": r.get("title", "")}
                        for r in data.get("organic", [])
                        if r.get("link")
                    ]
        except Exception:
            pass

    # 3. DuckDuckGo HTML fallback (no API key required)
    try:
        headers = {"User-Agent": settings.USER_AGENT}
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=headers) as client:
            resp = await client.get("https://html.duckduckgo.com/html/", params={"q": query})
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                results = []
                for a in soup.select("a.result__a")[:max_results]:
                    href = a.get("href", "")
                    if href.startswith("//"):
                        href = "https:" + href
                    if href.startswith("http"):
                        results.append({"url": href, "title": a.get_text(strip=True)})
                return results
    except Exception:
        pass

    return []


async def discover_official_links(base_url: str, html: str, official_domain: str, max_links: int = 4) -> list[str]:
    """Extract high-signal official links (pricing, features, integrations, automation) from a homepage."""
    found: list[str] = []
    seen = {base_url.rstrip("/")}

    if html:
        soup = BeautifulSoup(html, "lxml")
        priority_terms = ("pricing", "plans", "features", "automation", "integration", "limits", "overage")
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            full = urljoin(base_url, href)
            parsed = urlparse(full)
            if parsed.scheme not in ("http", "https"):
                continue
            if extract_domain(full) != official_domain:
                continue
            norm = full.split("#")[0].rstrip("/")
            if norm in seen:
                continue
            combined = (parsed.path + " " + a.get_text(" ", strip=True)).lower()
            if any(t in combined for t in priority_terms):
                seen.add(norm)
                found.append(norm)
                if len(found) >= max_links:
                    break

    # Add common fallback paths if we didn't find enough links
    for path in COMMON_OFFICIAL_PATHS:
        if len(found) >= max_links:
            break
        candidate = urljoin(base_url, path).rstrip("/")
        if candidate not in seen:
            seen.add(candidate)
            found.append(candidate)

    return found


async def fetch_page_respectfully(url: str, client: httpx.AsyncClient, max_redirects: int = 5) -> dict[str, Any]:
    """
    Fetch a single web page while respecting robots.txt, SSRF protections, and access restrictions.
    Re-validates scheme, hostname, and DNS-resolved IPs on the initial request and EVERY redirect hop.
    Never bypasses authentication, paywalls, CAPTCHAs, or 403/429 blocks.
    """
    current_url = url
    try:
        resp = None
        for _hop in range(max_redirects + 1):
            safe, norm_url, err = validate_url_for_fetch(current_url)
            if not safe or not norm_url:
                return {
                    "url": current_url,
                    "http_status": None,
                    "fetch_status": "BLOCKED",
                    "html": "",
                    "error": err or "Blocked unsafe URL.",
                }
            current_url = norm_url

            allowed = await check_robots_allowed(current_url, client)
            if not allowed:
                return {
                    "url": current_url,
                    "http_status": None,
                    "fetch_status": "BLOCKED",
                    "html": "",
                    "error": "Disallowed by robots.txt policy.",
                }

            resp = await client.get(
                current_url,
                timeout=settings.REQUEST_TIMEOUT_SECONDS,
                follow_redirects=False,
            )

            if resp.status_code in (301, 302, 303, 307, 308):
                location = resp.headers.get("location")
                if not location:
                    break
                current_url = urljoin(current_url, location)
                continue
            break

        if resp is None:
            return {
                "url": current_url,
                "http_status": None,
                "fetch_status": "FAILED",
                "html": "",
                "error": "No HTTP response received.",
            }

        if resp.status_code in (301, 302, 303, 307, 308):
            return {
                "url": current_url,
                "http_status": resp.status_code,
                "fetch_status": "FAILED",
                "html": "",
                "error": f"Exceeded maximum redirect limit ({max_redirects}).",
            }

        status = resp.status_code

        if status in (401, 403, 429):
            return {
                "url": str(resp.url),
                "http_status": status,
                "fetch_status": "BLOCKED",
                "html": "",
                "error": f"Access restricted (HTTP {status}). VerityAI does not bypass access controls.",
            }

        if status >= 400:
            return {
                "url": str(resp.url),
                "http_status": status,
                "fetch_status": "FAILED",
                "html": "",
                "error": f"HTTP {status} error while fetching page.",
            }

        content_type = resp.headers.get("content-type", "").lower()
        if "text/html" not in content_type and "text/plain" not in content_type:
            return {
                "url": str(resp.url),
                "http_status": status,
                "fetch_status": "FAILED",
                "html": "",
                "error": f"Unsupported content type: {content_type}",
            }

        html = resp.text
        # Detect simple CAPTCHA / anti-bot challenge pages without trying to bypass
        low_head = html[:4000].lower()
        if any(m in low_head for m in ("cf-browser-verification", "captcha-delivery", "verify you are human")):
            return {
                "url": str(resp.url),
                "http_status": status,
                "fetch_status": "BLOCKED",
                "html": "",
                "error": "Anti-bot/CAPTCHA challenge detected. Stopped without bypassing.",
            }

        return {
            "url": str(resp.url),
            "http_status": status,
            "fetch_status": "FETCHED",
            "html": html,
            "error": None,
        }
    except httpx.TimeoutException:
        return {
            "url": url,
            "http_status": None,
            "fetch_status": "FAILED",
            "html": "",
            "error": "Request timed out.",
        }
    except Exception as exc:
        return {
            "url": url,
            "http_status": None,
            "fetch_status": "FAILED",
            "html": "",
            "error": str(exc)[:300],
        }


async def collect_competitor_pages(
    competitor_name: str,
    official_url: str,
    country: str,
    currency: str,
    billing_cycle: str,
    include_third_party: bool = True,
    max_pages: int = 6,
) -> list[dict[str, Any]]:
    """
    Collect official and optional third-party pages for one competitor.
    Returns list of raw fetch dicts annotated with `source_category`.
    """
    official_domain = extract_domain(official_url)
    headers = {
        "User-Agent": settings.USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    collected: list[dict[str, Any]] = []
    visited: set[str] = set()

    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        # 1. Fetch confirmed official homepage
        base_res = await fetch_page_respectfully(official_url, client)
        base_res["source_category"] = "OFFICIAL"
        collected.append(base_res)
        visited.add(official_url.rstrip("/"))

        # 2. Discover & fetch official subpages (pricing, features, integrations, automation)
        official_budget = max(1, max_pages - (2 if include_third_party else 1))
        sublinks = await discover_official_links(
            official_url,
            base_res.get("html", ""),
            official_domain,
            max_links=official_budget,
        )
        for link in sublinks:
            if len(collected) >= max_pages:
                break
            norm = link.rstrip("/")
            if norm in visited:
                continue
            visited.add(norm)
            await asyncio.sleep(0.35)  # Polite rate limit
            res = await fetch_page_respectfully(link, client)
            res["source_category"] = "OFFICIAL"
            collected.append(res)

        # 3. Search & fetch independent third-party reviews/comparisons
        if include_third_party and len(collected) < max_pages:
            query = f"{competitor_name} email marketing pricing review {currency} {billing_cycle.lower()}"
            search_hits = await search_web(query, max_results=5)
            for hit in search_hits:
                if len(collected) >= max_pages:
                    break
                url = hit.get("url", "")
                if not url or url.rstrip("/") in visited:
                    continue
                hit_domain = extract_domain(url)
                if hit_domain == official_domain:
                    continue
                visited.add(url.rstrip("/"))
                await asyncio.sleep(0.35)
                res = await fetch_page_respectfully(url, client)
                res["source_category"] = "THIRD_PARTY"
                collected.append(res)

    return collected
