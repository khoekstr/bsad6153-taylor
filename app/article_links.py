"""Web links for articles in the research library."""
import ipaddress
import re
from urllib.parse import urlsplit


def external_url(value):
    """Allow web links without embedded credentials or local targets."""
    if not value or re.search(r"[\s\x00-\x1f\x7f]", value):
        return None
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        if parsed.scheme not in ("https", "http") or not host:
            return None
        if parsed.username or parsed.password or host == "localhost" or host.endswith(".local"):
            return None
        try:
            if not ipaddress.ip_address(host).is_global:
                return None
        except ValueError:
            if "." not in host:
                return None
        return value
    except ValueError:
        return None


def paper_link(paper):
    doi = paper["doi"]
    if doi and doi.lower().startswith("10."):
        doi = "https://doi.org/" + doi
    return external_url(doi) or external_url(paper["source_url"])
