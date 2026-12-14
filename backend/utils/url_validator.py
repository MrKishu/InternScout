import ipaddress, socket
from urllib.parse import urlparse

def is_safe_url(url):
    """Blocks non-http(s), localhost, private, link-local and metadata IPs."""
    try:
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname: return False
        for info in socket.getaddrinfo(p.hostname, None):
            ip = ipaddress.ip_address(info[4][0])
            if (ip.is_private or ip.is_loopback or ip.is_link_local
                    or ip.is_reserved or ip.is_multicast or ip.is_unspecified):
                return False
        return True
    except Exception:
        return False

def is_http_url(url):
    p = urlparse(url or "")
    return p.scheme in ("http", "https") and bool(p.hostname)
