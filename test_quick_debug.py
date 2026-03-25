"""Quick test to see what's broken"""
import requests

BASE_URL = "http://127.0.0.1:8000"

print("Testing chat flow and prices...\n")

# Test 1: First message
print("=" * 60)
print("Test 1: milk 1l")
print("=" * 60)
r1 = requests.post(f"{BASE_URL}/chat", json={"message": "milk 1l", "context": {}})
d1 = r1.json()
print(f"Status: {r1.status_code}")
print(f"Context returned: {d1.get('context', {})}")
print(f"Reply preview: {d1.get('reply', '')[:200]}...")

# Test 2: Continue conversation
if d1.get('context'):
    print("\n" + "=" * 60)
    print("Test 2: Continuing with 'whole'")
    print("=" * 60)
    r2 = requests.post(f"{BASE_URL}/chat", json={"message": "whole", "context": d1['context']})
    d2 = r2.json()
    print(f"Status: {r2.status_code}")
    print(f"Context returned: {d2.get('context', {})}")
    
    # Check for prices
    reply = d2.get('reply', '')
    import re
    prices = re.findall(r'€(\d+\.\d{2})', reply)
    print(f"\nPrices found: {prices[:5]}")
    if prices:
        print(f"Cheapest: €{min(map(float, prices)):.2f}")
        print(f"Most expensive: €{max(map(float, prices)):.2f}")
else:
    print("ERROR: No context returned from first message!")

# Test 3: Direct query
print("\n" + "=" * 60)
print("Test 3: whole milk 1l (direct)")
print("=" * 60)
r3 = requests.post(f"{BASE_URL}/chat", json={"message": "whole milk 1l", "context": {}})
d3 = r3.json()
reply3 = d3.get('reply', '')
prices3 = re.findall(r'€(\d+\.\d{2})', reply3)
print(f"Prices found: {prices3[:5]}")
if prices3:
    print(f"Cheapest: €{min(map(float, prices3)):.2f}")
