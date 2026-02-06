"""
TrustMRR MCP Server
====================
FastMCP server that scrapes https://trustmrr.com/ to extract
startup revenue data, marketplace listings, categories, and more.
"""

from __future__ import annotations

import json
import re
from typing import Any

import httpx
from bs4 import BeautifulSoup, Tag
from fastmcp import FastMCP

mcp = FastMCP(
    "TrustMRR Scraper",
    instructions=(
        "This server scrapes https://trustmrr.com/ — the database of verified "
        "startup revenues. Use the available tools to fetch startup listings, "
        "detail pages, category pages, marketplace data, and more."
    ),
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

BASE_URL = "https://trustmrr.com"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


async def _fetch(url: str) -> str:
    """Fetch a page and return its HTML content."""
    async with httpx.AsyncClient(
        headers=HEADERS, follow_redirects=True, timeout=30.0
    ) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.text


def _extract_next_data(html: str) -> dict[str, Any] | None:
    """Try to extract __NEXT_DATA__ JSON from a Next.js page."""
    soup = BeautifulSoup(html, "html.parser")
    script = soup.find("script", id="__NEXT_DATA__")
    if script and script.string:
        try:
            return json.loads(script.string)
        except json.JSONDecodeError:
            return None
    return None


def _clean(text: str | None) -> str:
    """Strip and normalise whitespace."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def _parse_startup_card(card: Tag) -> dict[str, Any]:
    """Parse a startup card element into a dict."""
    data: dict[str, Any] = {}

    # Link / slug
    link = card.find("a", href=True)
    if link:
        href = link.get("href", "")
        data["url"] = f"{BASE_URL}{href}" if href.startswith("/") else href
        slug = href.rstrip("/").split("/")[-1] if href else ""
        data["slug"] = slug

    # Name – usually in a heading or strong text
    texts = [_clean(t.get_text()) for t in card.find_all(["h2", "h3", "strong", "b"])]
    if texts:
        data["name"] = texts[0]

    # Revenue / Price / Multiple – grab all text and parse with regex
    full_text = _clean(card.get_text())
    data["raw_text"] = full_text

    # Try multiple revenue patterns
    rev = re.search(r"REVENUE[^$]*(\$[\d,.]+[kKmMbB]?)", full_text, re.IGNORECASE)
    if not rev:
        rev = re.search(r"Revenue\s*\(30d?\)\s*(\$[\d,.]+[kKmMbB]?)", full_text, re.IGNORECASE)
    if rev:
        data["revenue"] = rev.group(1)

    # Price / Asking Price
    price = re.search(r"(?:Asking\s*)?Price[^$]*(\$[\d,.]+[kKmMbB]?)", full_text, re.IGNORECASE)
    if price:
        data["price"] = price.group(1)

    # Multiple
    multiple = re.search(r"Multiple\s*([\d.]+x)", full_text, re.IGNORECASE)
    if multiple:
        data["multiple"] = multiple.group(1)

    total_rev = re.search(r"Total revenue\s*(\$[\d,]+)", full_text, re.IGNORECASE)
    if total_rev:
        data["total_revenue"] = total_rev.group(1)

    # Category
    cat_match = re.search(
        r"(Artificial Intelligence|SaaS|Developer Tools|Fintech|Productivity|"
        r"Marketing|E-commerce|Design Tools|No-Code|Analytics|Education|"
        r"Health & Fitness|Social Media|Content Creation|Sales|Customer Support|"
        r"Recruiting & HR|Games|Entertainment|Crypto & Web3|Community|"
        r"Green Tech|IoT & Hardware|Legal|Utilities|Real Estate|Travel|Food & Drink)",
        full_text,
    )
    if cat_match:
        data["category"] = cat_match.group(1)

    # For sale flag - check for explicit "FOR SALE" text or "Asking Price"
    data["for_sale"] = "FOR SALE" in full_text or "Asking Price" in full_text or "asking price" in full_text.lower()

    return data


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


@mcp.tool
async def get_homepage() -> dict[str, Any]:
    """
    Fetch the TrustMRR homepage and extract:
    - Recently listed for sale startups
    - Best deals this week
    - Leaderboard info
    - Available categories
    """
    html = await _fetch(BASE_URL)
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {}

    # Try __NEXT_DATA__ first for structured data
    next_data = _extract_next_data(html)
    if next_data:
        props = next_data.get("props", {}).get("pageProps", {})
        if props:
            result["page_props_keys"] = list(props.keys())
            # Attempt to extract startup data from structured JSON
            for key in ["startups", "forSale", "bestDeals", "leaderboard", "topStartups"]:
                if key in props:
                    result[key] = props[key]

    # Fallback / supplement with HTML parsing
    sections = soup.find_all("section")
    all_links = soup.find_all("a", href=re.compile(r"/startup/"))

    startups_found: list[dict[str, Any]] = []
    seen_slugs: set[str] = set()
    for link in all_links:
        href = link.get("href", "")
        slug = href.rstrip("/").split("/")[-1]
        if slug in seen_slugs:
            continue
        seen_slugs.add(slug)
        card_data = _parse_startup_card(link)
        if card_data.get("name") or card_data.get("slug"):
            startups_found.append(card_data)

    result["startups_from_html"] = startups_found

    # Categories
    cat_links = soup.find_all("a", href=re.compile(r"/category/"))
    categories = []
    seen_cats: set[str] = set()
    for cl in cat_links:
        href = cl.get("href", "")
        name = _clean(cl.get_text())
        if name and name not in seen_cats:
            seen_cats.add(name)
            categories.append({"name": name, "url": f"{BASE_URL}{href}" if href.startswith("/") else href})
    result["categories"] = categories

    return result


@mcp.tool
async def get_startup_detail(slug: str) -> dict[str, Any]:
    """
    Fetch detailed information about a specific startup.

    Args:
        slug: The startup's URL slug (e.g. 'seobot', 'agentgpt', 'rezi').
              You can get this from listing pages or by searching.
    """
    url = f"{BASE_URL}/startup/{slug}"
    html = await _fetch(url)
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {"slug": slug, "url": url}

    # __NEXT_DATA__
    next_data = _extract_next_data(html)
    if next_data:
        props = next_data.get("props", {}).get("pageProps", {})
        if props:
            # Often the startup data lives directly in pageProps
            for key in ["startup", "data", "revenue", "metrics"]:
                if key in props:
                    result[key] = props[key]
            if not any(k in result for k in ["startup", "data"]):
                result["page_props"] = props

    # HTML parsing
    full_text = _clean(soup.get_text())

    # Title
    h1 = soup.find("h1")
    if h1:
        result["name"] = _clean(h1.get_text())

    # Description – usually the first paragraph-like text after h1
    meta_desc = soup.find("meta", attrs={"name": "description"})
    if meta_desc:
        result["description"] = meta_desc.get("content", "")

    # All-time revenue
    rev_match = re.search(r"All-time revenue\s*(\$[\d,]+)", full_text)
    if rev_match:
        result["all_time_revenue"] = rev_match.group(1)

    # MRR + Active subscriptions
    # The page text concatenates these without spaces, e.g.:
    # "MRR (estimated)$96,9241282 active subscriptions"
    # where $96,924 is MRR and 1282 is subscriptions.
    # 
    # MRR values typically have comma-thousands format ($XX,XXX or $X,XXX,XXX)
    # Subscriptions are plain digits.
    # We split at the point where comma-formatted numbers end.
    
    combo_pattern = re.search(
        r"MRR\s*\(estimated\)\s*\$([\d]{1,3}(?:,\d{3})*)(\d+)\s*active subscriptions",
        full_text,
    )
    if combo_pattern:
        mrr_part = combo_pattern.group(1)
        subs_part = combo_pattern.group(2)
        result["mrr"] = f"${mrr_part}"
        result["active_subscriptions"] = subs_part
    else:
        # Fallback for properly separated values
        mrr_m = re.search(r"MRR\s*\(estimated\)\s*(\$[\d,]+)", full_text)
        if mrr_m:
            result["mrr"] = mrr_m.group(1)
        subs_m = re.search(r"([\d,]+)\s+active subscriptions", full_text)
        if subs_m:
            result["active_subscriptions"] = subs_m.group(1)

    # Ranking
    rank_match = re.search(r"Ranked #(\d+)", full_text)
    if rank_match:
        result["rank"] = int(rank_match.group(1))

    # Founded date
    founded_match = re.search(r"Founded\s+(\w+\s+\d{4})", full_text)
    if founded_match:
        result["founded"] = founded_match.group(1)

    # Country
    country_links = soup.find_all("a", href=re.compile(r"/country/"))
    if country_links:
        result["country"] = _clean(country_links[0].get_text())

    # Founder
    founder_links = soup.find_all("a", href=re.compile(r"/founder/"))
    if founder_links:
        founder_text = _clean(founder_links[0].get_text())
        # Clean up the founder name – remove prefix/suffix noise
        founder_text = re.sub(r"^Founder", "", founder_text).strip()
        founder_text = re.sub(r"[\d.]+[kKmM]?\s*followers.*$", "", founder_text).strip()
        result["founder"] = founder_text
        # Founder handle from href
        founder_href = founder_links[0].get("href", "")
        founder_handle = founder_href.rstrip("/").split("/")[-1]
        if founder_handle:
            result["founder_handle"] = founder_handle

    # Categories – only from the main content area, not footer
    main_el = soup.find("main") or soup
    cat_links = main_el.find_all("a", href=re.compile(r"/category/"))
    cats: list[str] = []
    seen_cats: set[str] = set()
    for c in cat_links:
        name = _clean(c.get_text())
        if name and name not in seen_cats:
            seen_cats.add(name)
            cats.append(name)
        # Stop after first batch (before footer categories)
        if len(cats) > 10:
            break
    if cats:
        result["categories"] = cats

    # Startup insights sections
    for label in [
        "VALUE PROPOSITION",
        "PROBLEM SOLVED",
        "PRICING",
        "TARGET AUDIENCE",
        "BUSINESS DETAILS",
        "ADDITIONAL INFO",
    ]:
        pattern = re.compile(rf"{label}\s+(.+?)(?:(?:VALUE PROPOSITION|PROBLEM SOLVED|PRICING|TARGET AUDIENCE|BUSINESS DETAILS|ADDITIONAL INFO|Claim this startup|Discover more)|$)")
        match = pattern.search(full_text)
        if match:
            result[label.lower().replace(" ", "_")] = _clean(match.group(1))

    # For sale info - check in full page text since it may be outside <main>
    full_text = _clean(soup.get_text())
    
    # Check if there's an asking price (definitive for-sale indicator)
    # Pattern: "Asking price:$275,000" - note the value ends before the multiple shows up
    # The price format is $NNN,NNN (with commas as thousands, not decimals)
    asking = re.search(r"asking\s*price[:\s]*\$([\d]{1,3}(?:,\d{3})*)", full_text, re.IGNORECASE)
    
    # Also check for "This startup is for sale"
    is_for_sale = "This startup is for sale" in full_text or asking is not None
    
    if is_for_sale:
        result["for_sale"] = True
        if asking:
            result["asking_price"] = f"${asking.group(1)}"
        # Look for multiple (2.6x revenue) - find in the for-sale section
        # The format is "2.6x revenue" where the number is typically 0.x to 9.x
        # We need to be careful about concatenated text like "$275,0002.6x"
        for_sale_section = re.search(r"for sale.*?([\d]\.\d+)x\s*revenue", full_text, re.IGNORECASE)
        if for_sale_section:
            result["asking_multiple"] = f"{for_sale_section.group(1)}x"
    else:
        result["for_sale"] = False

    # Visit link
    visit_link = soup.find("a", string=re.compile(r"Visit", re.I))
    if visit_link:
        result["website"] = visit_link.get("href", "")

    return result


@mcp.tool
async def get_category(
    category_slug: str,
) -> dict[str, Any]:
    """
    Fetch startups in a specific category.

    Args:
        category_slug: The category slug. Available slugs:
            ai, saas, developer-tools, fintech, productivity,
            marketing, ecommerce, design-tools, no-code, analytics,
            education, health-fitness, social-media, content-creation,
            sales, customer-support, recruiting-hr, games,
            entertainment, crypto-web3, community, green-tech,
            iot-hardware, legal, utilities, real-estate, travel, food-drink
    """
    url = f"{BASE_URL}/category/{category_slug}"
    html = await _fetch(url)
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {"category": category_slug, "url": url}

    # __NEXT_DATA__
    next_data = _extract_next_data(html)
    if next_data:
        props = next_data.get("props", {}).get("pageProps", {})
        if props:
            for key in ["startups", "category", "data"]:
                if key in props:
                    result[key] = props[key]

    # HTML parsing
    startup_links = soup.find_all("a", href=re.compile(r"/startup/"))
    startups: list[dict[str, Any]] = []
    seen: set[str] = set()
    for link in startup_links:
        href = link.get("href", "")
        slug = href.rstrip("/").split("/")[-1]
        if slug in seen:
            continue
        seen.add(slug)
        card = _parse_startup_card(link)
        if card.get("name") or card.get("slug"):
            startups.append(card)

    result["startups_from_html"] = startups
    result["count"] = len(startups)

    # Title
    h1 = soup.find("h1")
    if h1:
        result["title"] = _clean(h1.get_text())

    return result


@mcp.tool
async def get_marketplace(
    sort: str = "best-deals",
) -> dict[str, Any]:
    """
    Fetch the TrustMRR marketplace (startups for sale).

    Args:
        sort: Sort method. Use 'best-deals' (default) for the best deal
              ordering shown on the acquire page.
    """
    url = f"{BASE_URL}/acquire"
    html = await _fetch(url)
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {"url": url}

    # __NEXT_DATA__
    next_data = _extract_next_data(html)
    if next_data:
        props = next_data.get("props", {}).get("pageProps", {})
        if props:
            for key in ["startups", "listings", "data", "forSale"]:
                if key in props:
                    result[key] = props[key]

    # HTML
    startup_links = soup.find_all("a", href=re.compile(r"/startup/"))
    startups: list[dict[str, Any]] = []
    seen: set[str] = set()
    for link in startup_links:
        href = link.get("href", "")
        slug = href.rstrip("/").split("/")[-1]
        if slug in seen:
            continue
        seen.add(slug)
        card = _parse_startup_card(link)
        if card.get("name") or card.get("slug"):
            # All listings on /acquire are for sale
            card["for_sale"] = True
            startups.append(card)

    result["startups_from_html"] = startups
    result["count"] = len(startups)

    # Total count from page text
    full_text = _clean(soup.get_text())
    total_match = re.search(r"([\d,]+)\s*results", full_text)
    if total_match:
        result["total_results"] = total_match.group(1)

    return result


@mcp.tool
async def get_recently_added() -> dict[str, Any]:
    """Fetch recently added startups on TrustMRR."""
    url = f"{BASE_URL}/recent"
    html = await _fetch(url)
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {"url": url}

    next_data = _extract_next_data(html)
    if next_data:
        props = next_data.get("props", {}).get("pageProps", {})
        if props:
            for key in ["startups", "data", "recent"]:
                if key in props:
                    result[key] = props[key]

    startup_links = soup.find_all("a", href=re.compile(r"/startup/"))
    startups: list[dict[str, Any]] = []
    seen: set[str] = set()
    for link in startup_links:
        href = link.get("href", "")
        slug = href.rstrip("/").split("/")[-1]
        if slug in seen:
            continue
        seen.add(slug)
        card = _parse_startup_card(link)
        if card.get("name") or card.get("slug"):
            startups.append(card)

    result["startups_from_html"] = startups
    result["count"] = len(startups)

    h1 = soup.find("h1")
    if h1:
        result["title"] = _clean(h1.get_text())

    return result


@mcp.tool
async def get_stats() -> dict[str, Any]:
    """Fetch the TrustMRR stats page with aggregate platform statistics."""
    url = f"{BASE_URL}/stats"
    html = await _fetch(url)
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {"url": url}

    next_data = _extract_next_data(html)
    if next_data:
        props = next_data.get("props", {}).get("pageProps", {})
        if props:
            result["page_props"] = props

    full_text = _clean(soup.get_text())
    result["raw_stats_text"] = full_text[:3000]

    # Common stats
    for label in ["Total startups", "Total revenue", "Active startups"]:
        m = re.search(rf"{label}\s*([\d,$.\w]+)", full_text)
        if m:
            result[label.lower().replace(" ", "_")] = m.group(1)

    return result


@mcp.tool
async def scrape_page(url: str) -> dict[str, Any]:
    """
    Scrape any TrustMRR page and return its structured content.

    Args:
        url: Full URL of the TrustMRR page to scrape.
             Must start with https://trustmrr.com/
    """
    if not url.startswith("https://trustmrr.com"):
        return {"error": "Only TrustMRR URLs (https://trustmrr.com/*) are allowed."}

    html = await _fetch(url)
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {"url": url}

    # __NEXT_DATA__
    next_data = _extract_next_data(html)
    if next_data:
        props = next_data.get("props", {}).get("pageProps", {})
        if props:
            result["page_props"] = props

    # Title
    h1 = soup.find("h1")
    if h1:
        result["title"] = _clean(h1.get_text())

    # Meta description
    meta = soup.find("meta", attrs={"name": "description"})
    if meta:
        result["description"] = meta.get("content", "")

    # All startup links
    startup_links = soup.find_all("a", href=re.compile(r"/startup/"))
    startups: list[dict[str, Any]] = []
    seen: set[str] = set()
    for link in startup_links:
        href = link.get("href", "")
        slug = href.rstrip("/").split("/")[-1]
        if slug in seen:
            continue
        seen.add(slug)
        card = _parse_startup_card(link)
        if card.get("name") or card.get("slug"):
            startups.append(card)

    if startups:
        result["startups"] = startups
        result["startup_count"] = len(startups)

    # Main text content (trimmed)
    main = soup.find("main") or soup.find("body")
    if main:
        result["text_content"] = _clean(main.get_text())[:5000]

    return result


@mcp.tool
async def search_startups(query: str) -> dict[str, Any]:
    """
    Search for startups on TrustMRR by navigating to the search page.

    Args:
        query: Search query string (startup name, keyword, etc.)
    """
    url = f"{BASE_URL}/search?q={query}"
    html = await _fetch(url)
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {"query": query, "url": url}

    next_data = _extract_next_data(html)
    if next_data:
        props = next_data.get("props", {}).get("pageProps", {})
        if props:
            for key in ["startups", "results", "data", "searchResults"]:
                if key in props:
                    result[key] = props[key]

    startup_links = soup.find_all("a", href=re.compile(r"/startup/"))
    startups: list[dict[str, Any]] = []
    seen: set[str] = set()
    for link in startup_links:
        href = link.get("href", "")
        slug = href.rstrip("/").split("/")[-1]
        if slug in seen:
            continue
        seen.add(slug)
        card = _parse_startup_card(link)
        if card.get("name") or card.get("slug"):
            startups.append(card)

    result["startups_from_html"] = startups
    result["count"] = len(startups)

    return result


@mcp.tool
async def get_tech_stack_page() -> dict[str, Any]:
    """Fetch the TrustMRR tech stack page listing startups by technology."""
    url = f"{BASE_URL}/tech"
    html = await _fetch(url)
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {"url": url}

    next_data = _extract_next_data(html)
    if next_data:
        props = next_data.get("props", {}).get("pageProps", {})
        if props:
            result["page_props"] = props

    # Tech links
    tech_links = soup.find_all("a", href=re.compile(r"/tech/"))
    techs: list[dict[str, str]] = []
    seen: set[str] = set()
    for link in tech_links:
        name = _clean(link.get_text())
        href = link.get("href", "")
        if name and name not in seen:
            seen.add(name)
            techs.append({
                "name": name,
                "url": f"{BASE_URL}{href}" if href.startswith("/") else href,
            })

    result["technologies"] = techs
    result["count"] = len(techs)

    h1 = soup.find("h1")
    if h1:
        result["title"] = _clean(h1.get_text())

    return result


@mcp.tool
async def get_open_revenue() -> dict[str, Any]:
    """Fetch the open revenue page showing startups with public revenue data."""
    url = f"{BASE_URL}/open"
    html = await _fetch(url)
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {"url": url}

    next_data = _extract_next_data(html)
    if next_data:
        props = next_data.get("props", {}).get("pageProps", {})
        if props:
            for key in ["startups", "data"]:
                if key in props:
                    result[key] = props[key]

    startup_links = soup.find_all("a", href=re.compile(r"/startup/"))
    startups: list[dict[str, Any]] = []
    seen: set[str] = set()
    for link in startup_links:
        href = link.get("href", "")
        slug = href.rstrip("/").split("/")[-1]
        if slug in seen:
            continue
        seen.add(slug)
        card = _parse_startup_card(link)
        if card.get("name") or card.get("slug"):
            startups.append(card)

    result["startups_from_html"] = startups
    result["count"] = len(startups)

    h1 = soup.find("h1")
    if h1:
        result["title"] = _clean(h1.get_text())

    return result


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
