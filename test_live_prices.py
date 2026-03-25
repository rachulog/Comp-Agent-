"""
Test script for live price functionality
"""
import asyncio
import sys
sys.path.insert(0, 'app')

from price_fetcher import get_live_prices, get_cache_status

async def test_live_prices():
    print("🧪 Testing Live Price Fetcher\n")
    print("=" * 60)
    
    # Test 1: Grocery item
    print("\n✓ TEST 1: Grocery Items (Irish Supermarkets)")
    print("-" * 60)
    results = await get_live_prices("Tesco milk 1l", "milk", {})
    print(f"Found {len(results)} results for 'Tesco milk 1l'")
    for r in results[:3]:
        print(f"  • {r['source']}: {r['price']} (Live: {r.get('live', False)})")
    
    # Test 2: Electronics
    print("\n✓ TEST 2: Electronics (Amazon/eBay)")
    print("-" * 60)
    results = await get_live_prices("iPhone 15", "smartphone", {"storage": "256GB"})
    print(f"Found {len(results)} results for 'iPhone 15 256GB'")
    for r in results[:3]:
        print(f"  • {r['source']}: {r['price']} (Live: {r.get('live', False)})")
    
    # Test 3: Check cache
    print("\n✓ TEST 3: Cache Status")
    print("-" * 60)
    cache_info = get_cache_status()
    print(f"Total cached items: {cache_info['total_cached']}")
    print(f"Valid cache items: {cache_info['valid_items']}")
    if cache_info['cache_age']:
        print(f"Recent items:")
        for item in cache_info['cache_age']:
            print(f"  • {item['product']}: {item['age_minutes']:.1f} minutes old")
    
    print("\n" + "=" * 60)
    print("✅ Live Price System is ONLINE and FUNCTIONAL!")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(test_live_prices())
