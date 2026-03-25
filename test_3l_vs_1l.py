"""Test that milk 3l and 1l show different prices"""
import requests
import re

BASE_URL = "http://127.0.0.1:8000"

def extract_prices(html):
    """Extract price values from HTML response"""
    prices = re.findall(r'€(\d+\.\d{2})', html)
    return [float(p) for p in prices]

def test():
    print("\n" + "="*70)
    print("CRITICAL TEST: Verify 3L milk is more expensive than 1L milk")
    print("="*70 + "\n")
    
    # Test 1L milk
    print("🥛 Testing 1L whole milk...")
    resp1 = requests.post(f"{BASE_URL}/chat", json={"message": "milk 1l whole", "context": {}}, timeout=10)
    prices_1l = extract_prices(resp1.json()['reply'])
    print(f"   Found: {len(prices_1l)} prices")
    print(f"   Cheapest: €{min(prices_1l):.2f}" if prices_1l else "   No prices found")
    
    # Test 3L milk
    print("\n🥛 Testing 3L whole milk...")
    resp3 = requests.post(f"{BASE_URL}/chat", json={"message": "milk 3l whole", "context": {}}, timeout=10)
    prices_3l = extract_prices(resp3.json()['reply'])
    print(f"   Found: {len(prices_3l)} prices")
    print(f"   Cheapest: €{min(prices_3l):.2f}" if prices_3l else "   No prices found")
    
    # Verify
    print("\n" + "="*70)
    if prices_1l and prices_3l:
        if min(prices_3l) > min(prices_1l):
            print(f"✅ SUCCESS: 3L (€{min(prices_3l):.2f}) > 1L (€{min(prices_1l):.2f})")
        else:
            print(f"❌ FAILED: 3L (€{min(prices_3l):.2f}) should be > 1L (€{min(prices_1l):.2f})")
    else:
        print("❌ Missing price data")

if __name__ == "__main__":
    test()
