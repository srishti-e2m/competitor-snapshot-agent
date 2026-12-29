"""Web tools. Everything returned here is untrusted text."""
import ipaddress, os, socket
from urllib.parse import urljoin, urlparse, urldefrag
import httpx
from bs4 import BeautifulSoup

MAX_CHARS = 10000

def assert_public(url: str):
    """Block non-web schemes and private/internal addresses (SSRF)."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("only public http(s) URLs are allowed")
    for info in socket.getaddrinfo(p.hostname, None):
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise ValueError("private address blocked")

def clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "iframe", "svg", "template", "form"]):
        tag.decompose()
    for tag in soup.select('[hidden], [aria-hidden="true"], [style*="display:none"]'):
        tag.extract()
    return " ".join(soup.get_text(" ").split())

def research_links(html: str, base: str) -> list[dict]:
    """Return relevant navigation links for research on the same site."""
    soup = BeautifulSoup(html, "html.parser")
    host = (urlparse(base).hostname or "").removeprefix("www.")
    links, seen = [], set()
    for anchor in soup.select("a[href]"):
        url = urldefrag(urljoin(base, anchor["href"]))[0]
        title = " ".join(anchor.get_text(" ", strip=True).split())[:120]
        parsed = urlparse(url)
        if ((parsed.hostname or "").removeprefix("www.") != host or url in seen
                or not any(word in (title + " " + parsed.path).lower()
                           for word in ("menu", "product", "service", "pricing", "price",
                                        "about", "customer", "news", "press", "release"))):
            continue
        seen.add(url)
        links.append({"url": url, "title": title})
    return links[:40]

def extract(url: str) -> str:
    """Tavily renders pages that need JavaScript or refuse plain requests."""
    r = httpx.post("https://api.tavily.com/extract", timeout=30,
                   headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"}, json={"urls": [url]})
    r.raise_for_status()
    found = r.json().get("results") or []
    return found[0].get("raw_content", "")[:MAX_CHARS] if found else ""

def fetch_page(url: str) -> dict:
    assert_public(url)
    try:
        page = fetch_direct(url)
        if len(page["text"]) >= 500:
            return page
    except (httpx.HTTPError, ValueError):
        page = None
    text = extract(url)
    if text:
        return {"url": url, "text": text}
    if page:
        return page
    raise ValueError("page could not be read")

def fetch_direct(url: str) -> dict:
    with httpx.Client(timeout=15, headers={"User-Agent": "SnapshotAgent/1.0"}) as c:
        for _ in range(4):  # check every redirect hop
            assert_public(url)
            with c.stream("GET", url) as r:
                if r.is_redirect:
                    url = urljoin(url, r.headers["location"])
                    continue
                r.raise_for_status()
                if "text" not in r.headers.get("content-type", ""):
                    raise ValueError("not a text page")
                body = b""
                for chunk in r.iter_bytes():
                    body += chunk
                    if len(body) > 1_500_000:
                        break
                html = body.decode(r.encoding or "utf-8", "replace")
                soup = BeautifulSoup(html, "html.parser")
                title = soup.title.get_text(" ", strip=True) if soup.title else ""
                main = soup.find("main") or soup.find("article")
                text = clean_html(str(main)) if main else clean_html(html)
                if title and title not in text:
                    text = title + " " + text
                return {"url": url, "text": text[:MAX_CHARS], "title": title[:200],
                        "links": research_links(html, url)}
    raise ValueError("too many redirects")

def web_search(query: str) -> list[dict]:
    r = httpx.post("https://api.tavily.com/search", timeout=20,
                   headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"},
                   json={"query": query, "max_results": 5})
    r.raise_for_status()
    return [{"url": x["url"], "title": x.get("title", ""), "text": x.get("content", "")[:1200]}
            for x in r.json()["results"]]
