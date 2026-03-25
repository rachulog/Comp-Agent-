"""Debug price fetching to see what's being matched"""
import sys
sys.path.insert(0, r'c:\Users\Rachana L\Agentic\app')

import asyncio
from price_fetcher import price_fetcher

async def test_debug():
    print("\n" + "="*70)
    print("DEBUG: Check what prices are returned for 'milk whole 1l'")
    print("="*70 + "\n")
    
    results = await price_fetcher.fetch_grocery_prices("milk whole 1l", "dairy")
    
    print(f"Found {len(results)} results:\n")
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['source']:15} {r['price']:8} - Name: {r['name']}")
    
    print("\n" + "="*70)
    print("DEBUG: Check what prices are returned for 'milk whole 3l'")
    print("="*70 + "\n")
    
    results = await price_fetcher.fetch_grocery_prices("milk whole 3l", "dairy")
    
    print(f"Found {len(results)} results:\n")
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['source']:15} {r['price']:8} - Name: {r['name']}")

if __name__ == "__main__":
    asyncio.run(test_debug())
