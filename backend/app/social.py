"""Identify public social profiles linked by a company's own website."""
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

PLATFORMS = {
    "linkedin.com": "LinkedIn", "instagram.com": "Instagram", "x.com": "X",
    "twitter.com": "X", "youtube.com": "YouTube", "tiktok.com": "TikTok",
    "facebook.com": "Facebook",
}


def is_social_url(url):
    host = (urlparse(url).hostname or "").lower()
    return any(host == domain or host.endswith("." + domain) for domain in PLATFORMS)


def profile(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return None
    host = (parsed.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    platform = PLATFORMS.get(host)
    parts = [p for p in parsed.path.split("/") if p]
    if not platform or not parts:
        return None
    if platform == "LinkedIn":
        if len(parts) < 2 or parts[0].lower() != "company":
            return None
        handle = parts[1]
        path = f"/company/{handle}"
    elif platform in ("YouTube", "TikTok"):
        if not parts[0].startswith("@"):
            return None
        handle = parts[0][1:]
        path = f"/@{handle}"
    else:
        handle = parts[0]
        path = f"/{handle}"
    if not re.fullmatch(r"[a-zA-Z0-9._-]{2,100}", handle) or handle.lower() in {
        "share", "intent", "login", "watch", "p", "reel", "groups", "pages", "sharer", "home", "search",
    }:
        return None
    return {"platform": platform, "handle": handle, "url": f"https://{host}{path}"}


def linked_profiles(html=None, markdown=""):
    urls = []
    if html:
        soup = BeautifulSoup(html, "html.parser")
        urls.extend(a["href"] for a in soup.select("a[href]") if a["href"].startswith("http"))
    urls.extend(re.findall(r"\]\((https?://[^)\s]+)\)", markdown))
    found, seen = [], set()
    for url in urls:
        item = profile(url)
        if item and item["platform"] not in seen:
            found.append(item)
            seen.add(item["platform"])
    return found


def matches_post(url, item, title=""):
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    platform = PLATFORMS.get(host)
    if platform != item["platform"]:
        return False
    path = parsed.path.lower().strip("/")
    handle = item["handle"].lower()
    if platform == "LinkedIn":
        return path.startswith(f"posts/{handle}_") or path.startswith(f"posts/{handle}-")
    if platform == "X":
        return bool(re.match(rf"{re.escape(handle)}/status/\d+", path))
    if platform == "TikTok":
        return path.startswith(f"@{handle}/video/")
    if platform == "YouTube":
        return path.startswith(f"@{handle}/shorts/") or path.startswith(f"@{handle}/videos/")
    # Instagram and Facebook post IDs do not identify the author. Require the
    # linked account's handle in the public page title as well.
    return (path.startswith(("p/", "reel/", "posts/"))
            and bool(re.search(rf"(?<![\w.])@?{re.escape(handle)}(?![\w.])", title, re.I)))
