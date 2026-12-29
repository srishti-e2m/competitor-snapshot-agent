"""Research coverage and section checks for snapshot generation."""
import calendar
import re
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

TOPICS = {
    "offer": ("products services offerings menu", r"product|service|menu|coffee|food|software|platform|tool|sell|offer|solution|app\b|stationery|bookmark|greeting card|notebook|beverage"),
    "pricing": ("pricing prices plans costs", r"\b(?:pricing|prices?|priced|costs?|fees?|subscription|paid|plans?)\b|[$£€]\s*\d"),
    "audience": ("target customers who uses", r"audience|target|designed for|built for|serves|used by|customers include|customers are|for (?:small|large|business|teams|people|customers|consumers|students|professionals|book lovers|readers)"),
    "news": ("latest company announcements launches news", r"announc|launch|introduc|open(?:ed|ing)|release|partner|acquir|report|appoint|news"),
}


def section_relevant(section, claim, evidence):
    """Require topic evidence and avoid pricing-only audience descriptions."""
    pattern = TOPICS[section][1]
    if not re.search(pattern, claim, re.I) or not re.search(pattern, evidence, re.I):
        return False
    if section == "audience":
        target = (r"\b(?:targets?|targeted|designed for|built for|serves|used by|customers include|customers are"
                  r"|for business partners|for book lovers|for readers|for students|for professionals"
                  r"|for small businesses|for large businesses|for teams)\b")
        if (not re.search(target, claim, re.I) or not re.search(target, evidence, re.I)
                or re.search(r"pricing strategy|value.based pricing|premium pricing", claim, re.I)):
            return False
    if section == "pricing" and re.search(r"shipping|delivery", claim, re.I) and not re.search(
            r"subscription|plan|product|menu|drink|cost of|price of|priced", claim, re.I):
        return False
    if section == "pricing":
        price = r"[$£€]\s*\d|\b(?:pricing|prices?|priced|costs?|fees?|subscription)\b"
        return bool(re.search(price, claim, re.I) and re.search(price, evidence, re.I)
                    and not re.search(r"tuition|employee benefit|salary", claim, re.I))
    return True


def company_label(company):
    parsed = urlparse(company if "://" in company else "//" + company)
    if parsed.hostname and "." in parsed.hostname:
        return parsed.hostname.removeprefix("www.").split(".")[0].lower()
    return re.sub(r"[^a-z0-9]", "", company.lower())


def rank_result(item, company, section):
    host = (urlparse(item.get("url", "")).hostname or "").removeprefix("www.")
    label = company_label(company)
    official = bool(label and (host.split(".")[0] == label
                    or f".{label}." in f".{host}."))
    text = item.get("title", "") + " " + item.get("text", "") + " " + item.get("url", "")
    topic = bool(re.search(TOPICS[section][1], text, re.I))
    # For news, an article about the company is preferable to a generic homepage.
    article = bool(urlparse(item.get("url", "")).path.strip("/"))
    path = urlparse(item.get("url", "")).path.lower()
    paths = {
        "offer": ("menu", "product", "collection", "service", "shop"),
        "pricing": ("pricing", "price", "plans", "product", "shipping"),
        "audience": ("about", "our-story", "customer", "who-we", "use-case"),
        "news": ("news", "press", "release", "announc", "media"),
    }
    specific = any(part in path for part in paths[section])
    dated = section == "news" and str(date.today().year) in text
    return int(official) * 5 + int(specific) * 5 + int(topic) * 2 + int(article) + int(dated) * 8

def matches_company(item, company):
    label = company_label(company)
    identity = re.sub(r"[^a-z0-9]", "", (item.get("title", "") + " " + item.get("url", "")).lower())
    return len(label) >= 4 and label in identity


def excerpt(text, section, size=3500):
    match = re.search(TOPICS[section][1], text, re.I)
    start = max(0, match.start() - 700) if match else 0
    return text[start:start + size]


def extractive_candidate(section, sources, company, titles):
    """Return a verbatim page excerpt when a generated claim was rejected."""
    label = company_label(company)
    ordered = sorted(sources.items(), key=lambda pair:
                     (urlparse(pair[0]).hostname or "").removeprefix("www.").split(".")[0] == label,
                     reverse=True)
    for url, text in ordered:
        if not matches_company({"url": url, "title": titles.get(url, "")}, company):
            continue
        if section == "pricing" and "/products/" in url:
            title = re.split(r"\s+[|–—]\s+", titles.get(url, ""))[0].strip()
            if title and title in text:
                start = text.index(title)
                price = re.search(r"(?:Regular price|Sale price|Price|From)\s*([$£€]\s*\d+(?:\.\d{2})?)",
                                  text[start:start + len(title) + 220], re.I)
                if price:
                    evidence = text[start:start + len(title) + 220][:price.end()]
                    claim = f"{title} costs {price.group(1)}."
                    if len(evidence) <= 300:
                        return {"text": claim, "source": url, "evidence": evidence}
        if section == "news":
            months = "January|February|March|April|May|June|July|August|September|October|November|December"
            dates = list(re.finditer(rf"\b(?:{months})\s+\d{{4}}\b", text, re.I))
            for index, match in enumerate(dates):
                end = dates[index + 1].start() if index + 1 < len(dates) else len(text)
                evidence = text[match.start():min(end, match.end() + 140)].strip()
                month_year = re.search(rf"\b(?:{months})\s+\d{{4}}\b", evidence, re.I)
                try:
                    parsed = datetime.strptime(month_year.group(), "%B %Y")
                    first = parsed.date()
                    last = date(first.year, first.month, calendar.monthrange(first.year, first.month)[1])
                    if first < date.today() - timedelta(days=365) or last > date.today():
                        continue
                except (ValueError, AttributeError):
                    continue
                claim = re.sub(r"<[^>]+>|[#*]", "", evidence)
                claim = " ".join(claim.split())
                if section_relevant(section, claim, evidence):
                    return {"text": claim, "source": url, "evidence": evidence}
            continue
        candidates = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
        title = titles.get(url, "")
        if section == "offer" and title and any(x in title for x in (",", "&")):
            candidates.insert(0, title)
        for candidate in candidates:
            candidate = candidate.strip()
            if re.search(r"skip to|start an order|log in|add to cart|sign in", candidate, re.I):
                continue
            if section != "offer" and not re.search(r"[.!?]$", candidate):
                continue
            if section == "audience" and re.search(r"\b(?:19|20)\d{2}\b", candidate):
                continue
            if (25 <= len(candidate) <= 250 and candidate in text
                    and section_relevant(section, candidate, candidate)):
                return {"text": candidate, "source": url, "evidence": candidate}
    return None
