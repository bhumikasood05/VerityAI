import socket
import pytest
import httpx
from app.services.url_validator import is_safe_ip, validate_url, validate_url_for_fetch
from app.services.research_engine import fetch_page_respectfully


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",
        "10.0.0.1",
        "172.16.0.1",
        "172.31.255.254",
        "192.168.1.1",
        "169.254.169.254",  # AWS/GCP/Azure cloud metadata
        "169.254.1.10",     # link-local range
        "0.0.0.0",          # unspecified
        "224.0.0.1",        # multicast
        "240.0.0.1",        # reserved
        "::1",              # IPv6 loopback
        "::",               # IPv6 unspecified
        "fe80::1",          # IPv6 link-local
        "fc00::1",          # IPv6 unique local (private)
        "ff02::1",          # IPv6 multicast
        "::ffff:127.0.0.1",         # IPv4-mapped IPv6 loopback
        "::ffff:169.254.169.254",   # IPv4-mapped IPv6 metadata
    ],
)
def test_non_public_ips_rejected(ip):
    safe, err = is_safe_ip(ip)
    assert safe is False
    assert err is not None


@pytest.mark.parametrize("ip", ["93.184.216.34", "8.8.8.8", "2606:2800:220:1:248:1893:25c8:1946"])
def test_public_ips_allowed(ip):
    safe, err = is_safe_ip(ip)
    assert safe is True
    assert err is None


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:8000",
        "http://localhost/admin",
        "http://localhost.localdomain/",
        "http://169.254.169.254/latest/meta-data/",
        "http://169.254.0.1/",
        "http://[::1]:8080/",
        "http://[::ffff:169.254.169.254]/latest/meta-data/",
        "http://metadata.google.internal/computeMetadata/v1/",
        "javascript:alert(1)",
        "file:///etc/passwd",
        "ftp://example.com/file",
        "http://10.10.10.10/",
        "http://192.168.0.1/",
        "http://0.0.0.0/",
    ],
)
def test_validate_url_blocks_ssrf_targets(url):
    valid, _norm, _domain, err = validate_url(url)
    assert valid is False
    assert err is not None


@pytest.mark.parametrize(
    "url",
    [
        "https://mailchimp.com",
        "https://www.brevo.com/pricing/",
        "https://www.mailerlite.com",
    ],
)
def test_validate_url_allows_legitimate_public_urls(url):
    valid, norm, domain, err = validate_url(url)
    assert valid is True
    assert norm is not None
    assert domain is not None
    assert err is None


def test_dns_resolution_blocks_private_and_metadata(monkeypatch):
    def fake_getaddrinfo_metadata(*args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 80))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo_metadata)
    safe, _norm, err = validate_url_for_fetch("https://evil-rebind.example.com/")
    assert safe is False
    assert "169.254.169.254" in (err or "")


def test_dns_resolution_blocks_if_any_ip_is_private(monkeypatch):
    def fake_getaddrinfo_mixed(*args, **kwargs):
        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443)),
        ]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo_mixed)
    safe, _norm, err = validate_url_for_fetch("https://dual-dns.example.com/")
    assert safe is False
    assert "127.0.0.1" in (err or "")


@pytest.mark.asyncio
async def test_redirect_to_metadata_ip_blocked(monkeypatch):
    def fake_getaddrinfo_public(host, *args, **kwargs):
        if host == "public.example.com":
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 80))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo_public)

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(
            302,
            headers={"Location": "http://169.254.169.254/latest/meta-data/"},
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        res = await fetch_page_respectfully("https://public.example.com/start", client)
    assert res["fetch_status"] == "BLOCKED"
    assert "169.254.169.254" in (res["error"] or "")
