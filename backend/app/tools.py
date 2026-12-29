"""Web tools. Everything returned here is untrusted text."""
import ipaddress, os, socket
import re
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlparse, urldefrag
import httpx
from bs4 import BeautifulSoup
from .social import linked_profiles

MAX_CHARS = 10000

def assert_public(url: str):
    """Block non-web schemes and private/internal addresses (SSRF)."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("only public http(s) URLs are allowed")
    for info in socket.getaddrinfo(p.hostname, None):
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise ValueError("private address blocked")

def clean_html(html: str, structured: bool = False) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "iframe", "svg", "template", "form"]):
        tag.decompose()
    for tag in soup.select('[hidden], [aria-hidden="true"], [style*="display:none"]'):
        tag.extract()
    if structured:
        # Keep table rows and paragraphs separate so a price stays attached
        # to its product name in the text passed to the researcher.
        for row in soup.find_all("tr"):
            cells = row.find_all(["th", "td"], recursive=False)
            for cell in cells[:-1]:
                cell.append(" | ")
        for tag in soup.find_all(["p", "li", "tr", "h1", "h2", "h3", "h4", "section", "article", "br"]):
            tag.insert_after("\n")
        return "\n".join(" ".join(line.split()) for line in soup.get_text(" ").splitlines() if line.strip())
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
        if any(part in parsed.path.lower() for part in ("authentication", "/account", "/login", "/cart", "/checkout")):
            continue
        if ((parsed.hostname or "").removeprefix("www.") != host or url in seen
                or not any(word in (title + " " + parsed.path).lower()
                           for word in ("menu", "product", "service", "pricing", "price",
                                        "about", "faq", "customer", "news", "press", "release",
                                        "investor", "annual-report", "documentation", "help", "support", "media"))):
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
    except (httpx.HTTPError, ValueError):
        page = None
    if page and len(page["text"]) >= 500:
        text = page["text"]
        price_page = bool(re.search(r"menu|pricing|prices|/product/", page["url"], re.I))
        has_amount = bool(re.search(r"[$£€]\s*\d", text))
        needs_selection = bool(re.search(r"select (?:a |your |the )?(?:café|cafe|store|location)|"
                                         r"choose (?:a |your )?(?:store|location)", text, re.I))
        if not (price_page and not has_amount and needs_selection):
            return page
        # Some pages expose more content to the extraction service. Store-specific
        # prices may still require a location, in which case we keep the page.
        try:
            rendered = extract(page["url"])
        except httpx.HTTPError:
            return page
        if re.search(r"[$£€]\s*\d", rendered):
            page["text"] = rendered
            page["social_links"] = linked_profiles(markdown=rendered) or page.get("social_links", [])
        return page
    text = extract(url)
    if text:
        heading = re.search(r"(?m)^#\s+(.+)$", text)
        return {"url": url, "text": text, "title": heading.group(1).strip() if heading else "",
                "social_links": linked_profiles(markdown=text)}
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
                text = clean_html(str(main), structured=True) if main else clean_html(html, structured=True)
                if title and title not in text:
                    text = title + " " + text
                return {"url": url, "text": text[:MAX_CHARS], "title": title[:200],
                        "links": research_links(html, url), "social_links": linked_profiles(html=html)}
    raise ValueError("too many redirects")

def web_search(query: str) -> list[dict]:
    options = {"query": query, "max_results": 5}
    if re.search(r"\b(?:news|announcements)\b", query, re.I):
        options["topic"] = "news"
    r = httpx.post("https://api.tavily.com/search", timeout=20,
                   headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"},
                   json=options)
    r.raise_for_status()
    results = []
    for x in r.json()["results"]:
        published = None
        if x.get("published_date"):
            try:
                published = parsedate_to_datetime(x["published_date"]).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                pass
        results.append({"url": x["url"], "title": x.get("title", ""),
                        "text": x.get("content", "")[:1200], "published": published})
    return results
