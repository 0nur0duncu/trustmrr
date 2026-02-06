"""Test script for TrustMRR MCP server tools."""
import asyncio
from trustmrr_server import (
    get_homepage, get_startup_detail, get_category,
    get_marketplace, get_recently_added, get_stats,
    search_startups, get_tech_stack_page, get_open_revenue, scrape_page
)

async def test_all():
    print('=== Testing all TrustMRR MCP tools ===')
    
    print('\n1. get_homepage()...')
    r = await get_homepage()
    print(f'   Categories: {len(r.get("categories", []))}')
    print(f'   Startups: {len(r.get("startups_from_html", []))}')
    
    print('\n2. get_startup_detail("seobot")...')
    r = await get_startup_detail('seobot')
    print(f'   Name: {r.get("name")}')
    print(f'   MRR: {r.get("mrr")}')
    print(f'   All-time: {r.get("all_time_revenue")}')
    print(f'   Subscriptions: {r.get("active_subscriptions")}')
    print(f'   For sale: {r.get("for_sale")}')
    
    print('\n3. get_startup_detail("setter-ai-llc") [for sale]...')
    r = await get_startup_detail('setter-ai-llc')
    print(f'   Name: {r.get("name")}')
    print(f'   For sale: {r.get("for_sale")}')
    print(f'   Asking price: {r.get("asking_price")}')
    print(f'   Multiple: {r.get("asking_multiple")}')
    
    print('\n4. get_category("ai")...')
    r = await get_category('ai')
    print(f'   Count: {r.get("count")}')
    
    print('\n5. get_marketplace()...')
    r = await get_marketplace()
    print(f'   Count: {r.get("count")}')
    if r.get("startups_from_html"):
        s = r["startups_from_html"][0]
        print(f'   Sample: {s.get("name")} - {s.get("price")}')
    
    print('\n6. get_recently_added()...')
    r = await get_recently_added()
    print(f'   Count: {r.get("count")}')
    
    print('\n7. get_stats()...')
    r = await get_stats()
    print(f'   Keys: {list(r.keys())[:5]}')
    
    print('\n8. search_startups("gumroad")...')
    r = await search_startups('gumroad')
    print(f'   Count: {r.get("count")}')
    
    print('\n9. get_tech_stack_page()...')
    r = await get_tech_stack_page()
    print(f'   Technologies: {r.get("count")}')
    
    print('\n10. get_open_revenue()...')
    r = await get_open_revenue()
    print(f'   Count: {r.get("count")}')
    
    print('\n11. scrape_page("https://trustmrr.com/faq")...')
    r = await scrape_page('https://trustmrr.com/faq')
    print(f'   Title: {r.get("title")}')
    
    print('\n=== All tests passed! ===')

if __name__ == "__main__":
    asyncio.run(test_all())
