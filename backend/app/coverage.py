"""Research coverage and section checks for snapshot generation."""
import calendar
import re
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

TOPICS = {
    "offer": ("products services offerings menu", r"product|service|menu|coffee|food|software|platform|tool|sell|offer|solution|app\b|stationery|bookmark|greeting card|notebook|beverage"),
    "pricing": ("pricing prices plans costs", r"\b(?:pricing|prices?|priced|costs?|fees?|subscription|paid|plans?)\b|[$£€]\s*\d"),
    "audience": ("official about FAQ customers who uses", r"audience|target|designed for|built for|serves|used by|customers include|customers are|where people gather|gathering spaces for|for (?:small|large|business|teams|people|customers|consumers|students|professionals|a book lover|book lovers|readers)"),
    "news": ("launches new products latest news", r"announc|launch|introduc|open(?:s|ed|ing)|release|partner|acquir|report|appoint|news|unveil|\b(?:day|joins|returns|results)\b"),
}

# Explicit statements about the customers a company serves.
AUDIENCE_TARGET = re.compile(
    r"\b(?:helps? (?:[\w-]+\s+){0,2}(?:agencies|businesses|teams|companies|customers|"
    r"professionals|students|retailers|developers|consumers)|"
    r"(?:for|serves?|serving|supports?|used by|designed for|built for|created for|made for)\s+"
    r"(?:[\w-]+\s+){0,2}(?:agencies|businesses|teams|companies|customers|people|"
    r"professionals|students|retailers|developers|consumers|readers|shoppers|owners|users|partners))\b", re.I)


def audience_candidates(sources, company, titles):
    """Find explicit customer statements in fetched pages, keeping the exact passage."""
    found = []
    label = company_label(company)
    for url, text in sources.items():
        if not matches_company({"url": url, "title": titles.get(url, "")}, company):
            continue
        if re.search(r"privacy|cookie|/terms/|/policies/|/account|advertis", url, re.I):
            continue
        for sentence in re.split(r"\n+|(?<=[.!?])\s+(?=[A-Z])", text):
            sentence = re.sub(r"^[\s#*•-]+", "", sentence).strip()
            sentence = re.split(r"\s+Your browser does not support", sentence, maxsplit=1, flags=re.I)[0]
            partner = re.search(r"\bwhite[- ]label (?:growth )?partner for (?:digital )?agencies\b", sentence, re.I)
            if partner:
                phrase = partner.group()
                found.append((int((urlparse(url).hostname or "").removeprefix("www.").split(".")[0] == label) * 4 + 3,
                              {"text": phrase[0].upper() + phrase[1:].lower() + ".", "source": url, "evidence": phrase}))
            if not (25 <= len(sentence) <= 300 and AUDIENCE_TARGET.search(sentence)):
                continue
            if re.search(r"\b(?:event|conference|summit|webinar|festival|tickets|cookie|privacy)\b", sentence, re.I):
                continue
            host = (urlparse(url).hostname or "").removeprefix("www.")
            official = host == label + ".com" or host.endswith("." + label + ".com") or host.split(".")[0] == label
            context = bool(re.search(r"\b(?:we|our|helps?|serves?|partner|customers|clients|exists)\b", sentence, re.I))
            about = bool(re.search(r"about|faq|who-we|solutions|services", url, re.I))
            found.append((int(official) * 4 + int(context) * 2 + int(about),
                          {"text": sentence, "source": url, "evidence": sentence}))
    found.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in found]


def section_relevant(section, claim, evidence):
    """Require topic evidence and avoid pricing-only audience descriptions."""
    if section == "audience" and claim.lower().startswith("likely audience (inferred):"):
        # A labeled inference may be grounded in the actual offering even
        # when the company does not explicitly name its target customers.
        return bool(re.search(TOPICS["offer"][1], evidence, re.I)
                    and re.search(r"people|readers|lovers|customers|teams|businesses|students|"
                                  r"professionals|shoppers|owners|creators|users|buyers", claim, re.I))
    pattern = TOPICS[section][1]
    if section == "audience" and AUDIENCE_TARGET.search(claim) and AUDIENCE_TARGET.search(evidence):
        pattern = AUDIENCE_TARGET.pattern
    if not re.search(pattern, claim, re.I) or not re.search(pattern, evidence, re.I):
        return False
    if section == "audience":
        if re.search(r"privacy|cookies?|advertising companies|landlords?|personal data|ad preferences", claim, re.I):
            return False
        target = (r"\b(?:targets?|targeted|designed for|built for|created for|made for|customers include|customers are"
                  r"|for business partners|for book lovers|for readers|for students|for professionals"
                  r"|for a book lover|for small businesses|for large businesses|for teams"
                  r"|serves (?:small |large )?(?:customers|people|businesses|students|professionals|readers)"
                  r"|used by (?:small |large )?(?:customers|people|businesses|students|professionals|readers)"
                  r"|where people gather|gathering spaces for)\b")
        if (not (re.search(target, claim, re.I) or AUDIENCE_TARGET.search(claim))
                or not (re.search(target, evidence, re.I) or AUDIENCE_TARGET.search(evidence))
                or re.search(r"\b(?:event|conference|summit|webinar|festival|tickets)\b", claim, re.I)
                or re.search(r"pricing strategy|value.based pricing|premium pricing", claim, re.I)):
            return False
    if section == "pricing" and re.search(r"shipping|delivery", claim, re.I) and not re.search(
            r"subscription|plan|product|menu|drink|cost of|price of|priced", claim, re.I):
        return False
    if section == "pricing":
        price = r"[$£€]\s*\d|\b(?:pricing|prices?|priced|costs?|fees?|subscription)\b"
        return bool(re.search(price, claim, re.I) and re.search(price, evidence, re.I)
                    and not re.search(r"tuition|employee benefit|salary|discount|promo code|"
                                      r"\b(?:off|coupon)\b", claim, re.I))
    if section == "news" and re.search(r"\b(?:roundup|list of|openings list|latest news|news feed)\b", claim, re.I):
        return False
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
        "audience": ("about", "our-story", "faq", "audience", "who-we", "use-case"),
        "news": ("news", "press", "release", "announc", "media"),
    }
    specific = any(part in path for part in paths[section])
    dated = section == "news" and str(date.today().year) in text
    explicit_audience = section == "audience" and bool(re.search(
        r"for (?:book lovers|readers|customers)|designed for|built for|where people gather|gathering spaces for", text, re.I))
    story = section == "news" and bool(re.search(r"/(?:stories|press|news)/\d{4}/", path))
    document = section == "news" and path.endswith(".pdf")
    published = section == "news" and bool(item.get("published"))
    recency = 0
    if published:
        try:
            age = (date.today() - date.fromisoformat(item["published"])).days
            recency = max(0, 16 - age // 30) if 0 <= age <= 365 else -20
        except ValueError:
            pass
    audience_page = section == "audience" and bool(re.search(r"about|mission|faq|customer-experience|who-we", path))
    audience_location = section == "audience" and bool(re.search(r"/locations?/|/events?/", path))
    audience_story = section == "audience" and bool(re.search(r"/(?:press|stories)/\d{4}/|\.pdf$", path))
    event_headline = section == "news" and bool(re.search(r"launch|announc|introduc|unveil|opens|joins|returns", item.get("title", ""), re.I))
    return (int(official) * 5 + int(specific) * 5 + int(topic) * 2 + int(article) + int(dated) * 8
            + int(explicit_audience) * 20 + int(audience_page) * 30 - int(audience_story) * 10 - int(audience_location) * 25
            + int(story) * 12 + int(published) * 8 + int(event_headline) * 10 + recency - int(document) * 4)


MONEY = re.compile(r"(?:[$£€]\s*\d+(?:\.\d{1,2})?|\b(?:USD|GBP|EUR)\s*\d+(?:\.\d{1,2})?)", re.I)


def has_price(text):
    return bool(MONEY.search(text or ""))


def has_list_price(text):
    for match in MONEY.finditer(text or ""):
        before = text[max(0, match.start() - 35):match.start()]
        after = text[match.end():match.end() + 25]
        if not (re.match(r"\s*(?:off|discount)\b", after, re.I)
                or re.search(r"(?:save|discount of|shipping over|orders over)\s*$", before, re.I)):
            return True
    return False


def price_rank(item, company):
    """Prefer results that actually show amounts over unpriced ordering pages."""
    text = item.get("text", "")
    title = item.get("title", "")
    scoped = bool(re.search(r"vary by|varies by|depending on|per month|monthly|"
                            r"U\.S\.|United States|US planning|estimated|typical", text, re.I))
    return (int(has_list_price(text)) * 30 + int(scoped) * 4
            + int(bool(re.search(r"menu|pricing|prices|cost", title, re.I))) * 8
            + rank_result(item, company, "pricing"))


def price_candidates(sources, company, titles):
    """Extract short, attributable price passages from fetched pages only."""
    candidates = []
    for url, text in sources.items():
        title = titles.get(url, "")
        if not matches_company({"url": url, "title": title}, company):
            continue
        if not has_price(text):
            continue
        official = (urlparse(url).hostname or "").removeprefix("www.").split(".")[0] == company_label(company)
        if official:
            for candidate in product_prices(url, text, title):
                candidates.append((True, 2, "gift card" not in candidate["text"].lower(), candidate))
        # Preserve the original passage for citation verification. Markdown tables
        # and plain text sentences are both common extraction formats.
        parts = re.split(r"\n+|(?<=[.!?])\s+(?=[A-Z])", text)
        for part in parts:
            part = part.strip()
            if not (15 <= len(part) <= 350 and has_price(part)):
                continue
            topic = re.search(r"coffee|latte|drink|menu|sandwich|cappuccino|espresso|"
                             r"product|plan|subscription|month|year|price|cost|fee|"
                             r"starts? at|per\s+", part, re.I)
            table_row = ("|" in part and re.search(r"menu|pricing|prices|plans|cost", title, re.I)
                         and re.search(r"[a-zA-Z]{3,}", part.split("|")[0]))
            if not (topic or table_row):
                continue
            if re.search(r"suppose|hypothetical|for example|subtotal|\boff\b|reward|stars? per|"
                         r"discount|newsletter|salary|tax credit|!\[|regular price|sale price", part, re.I):
                continue
            clean = re.sub(r"^[\s*#|•-]+|[\s|]+$", "", part)
            clean = re.sub(r"\s*\|\s*", " — ", clean)
            clean = " ".join(clean.split())
            if not clean:
                continue
            scope = "US " if re.search(r"\bU\.S\.|United States|\bUS\b", text[:1600], re.I) else ""
            prefix = ("Source reports: " if official else
                      f"Third-party {scope}estimate: " if re.search(r"about|roughly|typical|representative|range", part, re.I)
                      else "Third-party source reports: ")
            if re.search(r"^(?:regular|sale|unit) price\b", clean, re.I):
                continue
            specific = len(part) <= 110 and bool(re.search(r"[:|]|\s[—–]\s", part))
            candidates.append((official, specific, bool(re.search(r"about|roughly|typical|range", part, re.I)),
                               {"text": prefix + clean, "source": url, "evidence": part}))
    candidates.sort(key=lambda c: (c[0], c[1], c[2]), reverse=True)
    return [c[3] for c in candidates]


def product_prices(url, text, title):
    """Keep the product name attached to a nearby, explicitly labeled price."""
    out = []
    amount = r"(?:[$£€]\s*\d+(?:\.\d{1,2})?(?:\s*(?:GBP|USD|EUR))?)"
    if "/products/" in url:
        name = re.split(r"\s+[|–—]\s+", title)[0].strip()
        start = text.find(name) if name else -1
        if start >= 0 and len(name) <= 120:
            match = re.search(rf"(?:Regular price|Sale price|Price)\s*(?:Sale price\s*)?({amount})",
                              text[start:start + len(name) + 250], re.I)
            if match:
                evidence = text[start:start + len(name) + 250][:match.end()]
                out.append({"text": f"{name} is listed at {match.group(1)}.",
                            "source": url, "evidence": evidence})
    # Collection and home pages often contain a product link followed by a price.
    pattern = rf"\[(?P<name>[^\]\n]{{5,120}})\]\(https?://[^)\s]+/products/[^)]+\)"
    for match in re.finditer(pattern, text, re.I):
        tail = text[match.end():match.end() + 150]
        price = re.search(rf"(?:Regular price|Sale price|Price)\s*(?:Sale price\s*)?({amount})", tail, re.I)
        if price:
            evidence = text[match.start():match.end() + price.end()]
            out.append({"text": f"{match.group('name')} is listed at {price.group(1)}.",
                        "source": url, "evidence": evidence})
    # Plain HTML extraction can put repeated product names on separate lines.
    for match in re.finditer(rf"(?:Regular price|Sale price|Price)\s*(?:Sale price\s*)?({amount})", text, re.I):
        before = text[max(0, match.start() - 260):match.start()]
        lines = list(re.finditer(r"[^\n]+", before))
        for line in reversed(lines[-4:]):
            name = line.group().strip().lstrip("#*- ")
            if (5 <= len(name) <= 120 and not re.search(r"price|unit|per|GBP|USD|[£$€]|https?://|\[|\]", name, re.I)
                    and not re.search(r"^(?:shop|new arrivals|collection|products)$", name, re.I)):
                evidence = before[line.start():] + text[match.start():match.end()]
                if len(evidence) <= 350:
                    out.append({"text": f"{name} is listed at {match.group(1)}.",
                                "source": url, "evidence": evidence})
                break
    return out

def matches_company(item, company):
    label = company_label(company)
    identity = re.sub(r"[^a-z0-9]", "", (item.get("title", "") + " " + item.get("url", "")).lower())
    if len(label) >= 4:
        return label in identity
    if len(label) == 3:
        host = (urlparse(item.get("url", "")).hostname or "").removeprefix("www.").split(".")[0]
        return host.startswith(label) and bool(re.search(rf"\b{re.escape(label)}\b", item.get("title", ""), re.I))
    return False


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
        if section == "audience" and re.search(r"privacy|cookie|landlord|/policies/|/terms/|/account|advertis", url, re.I):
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
            headline = re.split(r"\s+[-|–—]\s+", titles.get(url, ""))[0].strip()
            if (re.search(r"/(?:stories|press|news)/\d{4}/", url) and headline
                    and re.search(TOPICS["news"][1], headline, re.I)):
                heading = re.search(re.escape(headline), text, re.I)
                dated = re.search(rf"\b(?:{months})\s+\d{{1,2}},\s+\d{{4}}\b", text[:1800], re.I)
                if heading and dated:
                    start, end = min(heading.start(), dated.start()), max(heading.end(), dated.end())
                    try:
                        published = datetime.strptime(dated.group(), "%B %d, %Y").date()
                    except ValueError:
                        published = date.min
                    if end - start <= 650 and date.today() - timedelta(days=365) <= published <= date.today():
                        evidence = text[start:end]
                        return {"text": f"{headline} ({dated.group()}).", "source": url, "evidence": evidence}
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
        candidates = re.split(r"\n+|(?<=[.!?])\s+(?=[A-Z])", text)
        title = titles.get(url, "")
        if section == "offer" and title and any(x in title for x in (",", "&")):
            candidates.insert(0, title)
        for candidate in candidates:
            candidate = candidate.strip()
            if section == "audience":
                cleaned = re.sub(r"^[\s#*•-]+", "", candidate)
                if (re.search(r"coffeehouse|café|cafe", cleaned, re.I)
                        and re.search(r"gathering spaces|where people gather", cleaned, re.I)
                        and re.search(r"handcrafted beverages|coffee", cleaned, re.I)):
                    return {"text": "Likely audience (inferred): customers seeking handcrafted beverages and a place to gather.",
                            "source": url, "evidence": candidate}
                if (20 <= len(cleaned) <= 300 and "?" not in cleaned
                        and section_relevant(section, cleaned, candidate)):
                    return {"text": cleaned, "source": url, "evidence": candidate}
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
