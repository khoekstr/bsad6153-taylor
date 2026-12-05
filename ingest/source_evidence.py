"""Read public article evidence without forwarding provider or database credentials."""
import io
import ipaddress
import re
import socket
from urllib.parse import urljoin, urlsplit

import certifi
from bs4 import BeautifulSoup
from pypdf import PdfReader
import urllib3

MAX_BYTES = 16 * 1024 * 1024


def usable(text):
    if not isinstance(text,str):
        return False
    words = re.findall(r"[^\W\d_]{2,}", text or "", re.UNICODE)
    return len(words) >= 12 and len(set(w.lower() for w in words)) >= 6


def clean(text):
    return " ".join((text or "").replace("\x00", " ").split())


def download(url):
    for _ in range(5):
        u = urlsplit(url)
        if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password or u.port not in (None, 80, 443):
            raise ValueError("Use a public article link.")
        port = u.port or (443 if u.scheme == "https" else 80)
        addresses = [a[4][0] for a in socket.getaddrinfo(u.hostname, port, type=socket.SOCK_STREAM)]
        ips = [ipaddress.ip_address(a) for a in addresses]
        if not ips or not all(ip.is_global and not ip.is_multicast for ip in ips):
            raise ValueError("A public article link is required.")
        # Pin the verified address, retaining the original TLS and HTTP host.
        pool = (urllib3.HTTPSConnectionPool(addresses[0], port, server_hostname=u.hostname,
                assert_hostname=u.hostname, ca_certs=certifi.where()) if u.scheme == "https"
                else urllib3.HTTPConnectionPool(addresses[0], port))
        try:
            with pool.urlopen("GET", (u.path or "/") + ("?" + u.query if u.query else ""),
                    headers={"Host": u.netloc, "User-Agent": "ResearchLibrary/1.0"},
                    timeout=urllib3.Timeout(connect=4, read=10), retries=False, redirect=False,
                    preload_content=False) as res:
                if res.status in (301,302,303,307,308) and res.headers.get("location"):
                    url = urljoin(url, res.headers["location"])
                    continue
                if res.status != 200:
                    raise ValueError("The publisher did not provide the article.")
                data = res.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise ValueError("Article exceeds the 16 MB download limit.")
                return data, url
        finally:
            pool.close()
    raise ValueError("Too many redirects.")


def extract(data, url="", filename=""):
    if len(data) > MAX_BYTES:
        raise ValueError("The article exceeds 16 MB.")
    doi = None
    if data.startswith(b"%PDF"):
        reader = PdfReader(io.BytesIO(data))
        title = clean(getattr(reader.metadata, "title", "") or filename)
        pages = []
        for page in reader.pages[:20]:
            pages.append(page.extract_text() or "")
            if sum(map(len, pages)) > 40000:
                break
        body = "\n".join(pages)
        # Prefer the article's prose over its cover and table of contents.
        match = re.search(r"(?:^|\n)\s*(?:abstract|introduction)\s*[:.\n]\s*(.{100,})", body, re.I | re.S)
        text = clean(match.group(1) if match else body)
    else:
        soup = BeautifulSoup(data, "html.parser")
        def meta(name):
            node = soup.find("meta", attrs={"name": re.compile("^"+name+"$", re.I)})
            return clean(node.get("content")) if node else ""
        title = meta("citation_title") or clean(soup.title.get_text(" ") if soup.title else "")
        doi = meta("citation_doi") or None
        section = soup.select_one("section.abstract, div.abstract, section#abstract, div#abstract")
        text = meta("citation_abstract") or (section.get_text(" ", strip=True) if section else "")
        if not usable(text):
            article = soup.select_one("article, [itemprop=articleBody], .article-body, .article__body")
            text = " ".join(p.get_text(" ", strip=True) for p in article.select("p")) if article else ""
        if not usable(text):
            pdf = meta("citation_pdf_url")
            if url and pdf:
                payload, final = download(urljoin(url, pdf))
                if payload.startswith(b"%PDF"):
                    result = extract(payload, final, title)
                    result.update(title=title or result["title"], doi=doi)
                    return result
    if not usable(text):
        raise ValueError("No readable article passage was available.")
    return dict(title=title, excerpt=clean(text)[:24000], evidence_url=url, doi=doi)


def read_link(url):
    data, final = download(url)
    return extract(data, final)


def recover(record):
    locations = [record.get("primary_location") or {}, record.get("best_oa_location") or {}]
    urls = [loc.get(k) for loc in locations for k in ("landing_page_url", "pdf_url")]
    urls.append((record.get("open_access") or {}).get("oa_url"))
    for url in dict.fromkeys(u for u in urls if u):
        try:
            return read_link(url)
        except Exception:
            # One inaccessible publisher must not roll back an otherwise valid batch.
            continue
    return None
