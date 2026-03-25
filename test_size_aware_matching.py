"""Test size-aware price matching - verify 3L and 1L milk show different prices"""
import asyncio
import sys
sys.path.insert(0, r'c:\Users\Rachana L\Agentic\app')

from price_fetcher import price_fetcher

async def test_size_matching():
    """Test that size-aware matching returns correct prices"""
    
    print("=" * 70)
    print("TEST: Size-Aware Price Matching")
    print("=" * 70)
    
    test_cases = [
        ("milk whole 1l", "Should return 1L prices"),
        ("milk whole 3l", "Should return 3L prices"),
        ("coffee 250g", "Should return 250g coffee"),
        ("coffee 1kg", "Should return 1kg coffee"),
    ]
    
    for product_name, description in test_cases:
        print(f"\n{'🔍 Testing:':20} {product_name:25} ({description})")
        print("-" * 70)
        
        results = await price_fetcher.fetch_all_prices(product_name, "dairy" if "milk" in product_name else "coffee", {})
        
        if not results:
            print("❌ No results found!")
            continue
        
        # Show first 5 results
        print(f"Found {len(results)} results. Top 5:")
        for i, result in enumerate(results[:5], 1):
            source = result['source']
            price = result['price']
            print(f"  {i}. {source:15} {price:8} (from: {product_name})")
        
        # Extract prices to verify they're reasonable
        prices = [float(r['price'].replace('€', '').replace('$', '')) for r in results[:3]]
        
        if "3l" in product_name.lower():
            # 3L should be more expensive than 1L
            if all(p > 2.0 for p in prices):  # 3L typically > €2
                print("✓ Prices look correct for 3L (> €2.00)")
            else:
                print("⚠️  Warning: 3L prices might be too low:", prices)
        elif "1l" in product_name.lower():
            # 1L should be cheaper than 3L
            if all(0.5 < p < 2.0 for p in prices):  # 1L typically €0.99-€1.35
                print("✓ Prices look correct for 1L (< €2.00)")
            else:
                print("⚠️  Warning: 1L prices might be wrong:", prices)
        elif "1kg" in product_name.lower():
            # 1kg coffee should be > €15
            if all(p > 15.0 for p in prices):
                print("✓ Prices look correct for 1kg coffee (> €15.00)")
            else:
                print("⚠️  Warning: 1kg prices might be too low:", prices)
        elif "250g" in product_name.lower():
            # 250g coffee should be < €10
            if all(p < 10.0 for p in prices):
                print("✓ Prices look correct for 250g coffee (< €10.00)")
            else:
                print("⚠️  Warning: 250g prices might be too high:", prices)

if __name__ == "__main__":
    asyncio.run(test_size_matching())
