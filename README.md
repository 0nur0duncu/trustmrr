# TrustMRR MCP Server

A FastMCP-based Model Context Protocol server for scraping and analyzing startup data from [TrustMRR](https://trustmrr.com/), the database of verified startup revenues.

## Overview

TrustMRR MCP Server provides programmatic access to over 1,200 startups with verified revenue data through Stripe, LemonSqueezy, Polar, and other payment providers. This server enables AI assistants and automation tools to query startup metrics, market trends, and acquisition opportunities.

## Features

- **Comprehensive Data Extraction**: Parse startup metrics including MRR, total revenue, active subscriptions, pricing, and acquisition details
- **Multiple Query Methods**: Access data by category, marketplace listings, search queries, or individual startup details
- **Verified Revenue Data**: All revenue metrics are verified through official payment provider APIs
- **Real-time Information**: Fetch current listings, recently added startups, and up-to-date statistics
- **Flexible Scraping**: Custom page scraper for any TrustMRR URL

## Installation

### Prerequisites

- Python 3.10 or higher
- pip or uv package manager
- VS Code with MCP support (optional)

### Setup

1. Clone or download this repository:

```bash
cd trustmrr
```

2. Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # macOS/Linux
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

Or using uv:

```bash
uv pip install -r requirements.txt
```

## Configuration

### VS Code MCP Integration

Add the server to your VS Code MCP configuration (`.vscode/mcp.json`):

```json
{
  "servers": {
    "trustmrr-scraper": {
      "command": "path/to/.venv/Scripts/python.exe",
      "args": ["path/to/trustmrr_server.py"]
    }
  }
}
```

### Standalone Usage

Run the server directly:

```bash
python trustmrr_server.py
```

## Available Tools

### get_homepage

Retrieve the TrustMRR homepage with featured content.

**Returns:**
- Recently listed startups for sale
- Best deals of the week
- Top startups leaderboard
- Available categories

**Example:**
```python
result = await get_homepage()
print(f"Found {len(result['startups_from_html'])} startups")
print(f"Categories: {len(result['categories'])}")
```

### get_startup_detail

Fetch comprehensive details about a specific startup.

**Parameters:**
- `slug` (string): The startup's URL slug (e.g., 'seobot', 'agentgpt', 'rezi')

**Returns:**
- Startup name and description
- Monthly Recurring Revenue (MRR)
- All-time revenue
- Active subscriptions count
- Ranking on platform
- For-sale status and asking price
- Revenue multiple
- Founder information
- Categories
- Country and founding date

**Example:**
```python
startup = await get_startup_detail('seobot')
print(f"{startup['name']}: {startup['mrr']} MRR")
print(f"Total revenue: {startup['all_time_revenue']}")
```

### get_category

List all startups in a specific category.

**Parameters:**
- `category_slug` (string): Category identifier

**Available Categories:**
- `ai` - Artificial Intelligence
- `saas` - Software as a Service
- `developer-tools` - Developer Tools
- `fintech` - Financial Technology
- `productivity` - Productivity
- `marketing` - Marketing
- `ecommerce` - E-commerce
- `design-tools` - Design Tools
- `no-code` - No-Code
- `analytics` - Analytics
- `education` - Education
- `health-fitness` - Health & Fitness
- `social-media` - Social Media
- `content-creation` - Content Creation
- `sales` - Sales
- `customer-support` - Customer Support
- `recruiting-hr` - Recruiting & HR
- `games` - Games
- `entertainment` - Entertainment
- `crypto-web3` - Crypto & Web3
- `community` - Community
- `green-tech` - Green Tech
- `iot-hardware` - IoT & Hardware
- `legal` - Legal
- `utilities` - Utilities
- `real-estate` - Real Estate
- `travel` - Travel
- `food-drink` - Food & Drink

**Example:**
```python
ai_startups = await get_category('ai')
print(f"Found {ai_startups['count']} AI startups")
```

### get_marketplace

Access the marketplace of startups for sale.

**Parameters:**
- `sort` (string, optional): Sort method (default: 'best-deals')

**Returns:**
- List of startups for sale with:
  - Asking price
  - Monthly revenue
  - Revenue multiple
  - Category
  - Growth metrics

**Example:**
```python
marketplace = await get_marketplace()
for startup in marketplace['startups_from_html'][:5]:
    print(f"{startup['name']}: {startup.get('price', 'N/A')}")
```

### get_recently_added

Retrieve the most recently added startups to the platform.

**Example:**
```python
recent = await get_recently_added()
print(f"Recently added: {recent['count']} startups")
```

### get_stats

Fetch aggregate platform statistics.

**Returns:**
- Total number of startups
- Total verified revenue
- Active startups count
- Other platform metrics

**Example:**
```python
stats = await get_stats()
print(stats['raw_stats_text'])
```

### search_startups

Search for startups by name or keyword.

**Parameters:**
- `query` (string): Search query

**Example:**
```python
results = await search_startups('AI')
print(f"Found {results['count']} results")
```

### get_tech_stack_page

Browse startups organized by technology stack.

**Returns:**
- List of technologies
- Startups using each technology

**Example:**
```python
tech = await get_tech_stack_page()
print(f"Technologies tracked: {tech['count']}")
```

### get_open_revenue

Access startups that have publicly shared their revenue data.

**Example:**
```python
open_revenue = await get_open_revenue()
for startup in open_revenue['startups_from_html']:
    print(f"{startup['name']}: {startup.get('total_revenue', 'N/A')}")
```

### scrape_page

Scrape any TrustMRR page with a custom URL.

**Parameters:**
- `url` (string): Full TrustMRR URL (must start with https://trustmrr.com/)

**Returns:**
- Page title
- Meta description
- Extracted startup data
- Main text content

**Example:**
```python
page = await scrape_page('https://trustmrr.com/faq')
print(page['title'])
```

## Data Structure

### Startup Card (from listings)

```python
{
    "name": str,
    "slug": str,
    "url": str,
    "revenue": str,          # e.g., "$8.9k"
    "price": str,            # e.g., "$275k"
    "multiple": str,         # e.g., "2.6x"
    "category": str,
    "for_sale": bool,
    "total_revenue": str,
    "raw_text": str
}
```

### Startup Detail

```python
{
    "slug": str,
    "url": str,
    "name": str,
    "description": str,
    "all_time_revenue": str,
    "mrr": str,
    "active_subscriptions": str,
    "rank": int,
    "founded": str,
    "country": str,
    "founder": str,
    "founder_handle": str,
    "categories": List[str],
    "for_sale": bool,
    "asking_price": str,     # if for_sale
    "asking_multiple": str,  # if for_sale
    "website": str
}
```

## Testing

Run the test suite to verify all tools are working:

```bash
python test_server.py
```

Expected output:
```
=== Testing all TrustMRR MCP tools ===

1. get_homepage()...
   Categories: 20
   Startups: 57

2. get_startup_detail("seobot")...
   Name: SEOBOT
   MRR: $96,924
   ...

=== All tests passed! ===
```

## Architecture

The server is built with:

- **FastMCP**: Modern Python framework for MCP servers
- **httpx**: Async HTTP client for web requests
- **BeautifulSoup4**: HTML parsing and data extraction

Key components:

1. **HTML Parsing**: Extracts structured data from TrustMRR pages
2. **Regex Patterns**: Handles concatenated text and various data formats
3. **Data Normalization**: Cleans and standardizes extracted values
4. **Error Handling**: Graceful fallbacks for missing or malformed data

## Best Practices

### Rate Limiting

Be respectful of TrustMRR's servers:
- Implement delays between requests for bulk operations
- Cache results when appropriate
- Avoid concurrent requests to the same domain

### Error Handling

All tools return structured data. Check for key existence:

```python
startup = await get_startup_detail('example')
mrr = startup.get('mrr', 'Not available')
```

### Data Validation

Revenue metrics may be in different formats:
- `$1,389,801` - Full number with commas
- `$96k` - Thousands abbreviation
- `$2.5M` - Millions abbreviation

Parse accordingly based on your use case.

## Limitations

- Some pages require JavaScript rendering (search, stats may have limited data)
- Revenue data is updated hourly on TrustMRR
- For-sale status may change; verify with the actual listing
- Category parsing may include footer links; first 10 are typically accurate

## Contributing

Contributions are welcome. Please ensure:

1. Code follows existing patterns
2. Regex patterns are well-tested
3. Documentation is updated
4. Tests pass successfully

## License

This project is provided as-is for educational and research purposes. Please respect TrustMRR's terms of service when using this scraper.

## Disclaimer

This is an unofficial tool and is not affiliated with or endorsed by TrustMRR. All data belongs to TrustMRR and the respective startup owners. Use responsibly and in accordance with TrustMRR's terms of service.

## Support

For issues, questions, or feature requests, please refer to the project repository or contact the maintainer.

## Version History

### v1.0.0 (2026-02-06)
- Initial release
- 11 core tools for data extraction
- Support for all major TrustMRR pages
- Comprehensive startup detail parsing
- Marketplace and category browsing
- Search functionality
- Tech stack and open revenue tools
