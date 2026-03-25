"""Test real user scenarios"""
import requests
import re

BASE_URL = "http://127.0.0.1:8000"

def extract_prices(html):
    """Extract price values from HTML response"""
    prices = re.findall(r'€(\d+\.\d{2})', html)
    return [float(p) for p in prices]

scenarios = [
    ("milk 3l", "3L milk - should auto-detect size and show 3L prices"),
    ("coffee 1kg", "1kg coffee - should show 1kg prices"),
    ("eggs 12 pack", "12-pack eggs - should show 12-pack prices"),
    ("whole milk 1l", "Whole milk 1L - type and size specified"),
]

print("\n" + "="*70)
print("SMART PRICE COMPARISON - USER SCENARIOS")
print("="*70)

for query, description in scenarios:
    print(f"\n📝 User: \"{query}\"")
    print(f"   ({description})")
    
    response = requests.post(f"{BASE_URL}/chat", json={"message": query, "context": {}}, timeout=10)
    
    if response.status_code == 200:
        result = response.json()
        reply = result['reply']
        context = result.get('context', {})
        
        # Check if went to price comparison
        if not context.get('asking_for_spec'):
            prices = extract_prices(reply)
            if prices:
                print(f"   ✅ Went to price comparison instantly")
                print(f"   💰 Found {len(prices)} prices: €{min(prices):.2f} - €{max(prices):.2f}")
            else:
                print(f"   ⚠️  Went to price comparison but no prices found")
        else:
            print(f"   ❓ Still asking for: {context.get('relevant_specs')}")
            print(f"   ✓ Pre-filled: {context.get('specs')}")
    else:
        print(f"   ❌ Error: {response.status_code}")

print("\n" + "="*70)
