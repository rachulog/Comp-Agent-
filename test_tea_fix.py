#!/usr/bin/env python3
"""Test that tea now searches Irish grocery retailers, not just eBay"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

print("\n" + "="*60)
print("TESTING TEA SEARCH FIX")
print("="*60)

# Test 1: Search for "tea"
print("\nTest 1: Searching for 'tea'...\n")
response = requests.post(f"{BASE_URL}/chat", json={"message": "tea"})
data = response.json()
print(f"Status: {response.status_code}")

# Extract context to see which category was detected
context = data.get("context", {})
print(f"Category detected: {context.get('product_category', 'unknown')}")
print(f"Specs: {context.get('specs', {})}")

# Check if it's asking a question (for grocery items) or going straight to price search
is_asking_for_spec = context.get("asking_for_spec", False)
print(f"Asking for spec: {is_asking_for_spec}")

if is_asking_for_spec:
    print("\n✅ Tea is being treated as a grocery item (asking for specs)")
    
    # Test 2: Complete the spec question
    print("\nTest 2: Answering with 'black'...\n")
    response2 = requests.post(f"{BASE_URL}/chat", json={
        "message": "black",
        "context": context
    })
    data2 = response2.json()
    reply = data2.get("reply", "")
    
    # Check if it's getting prices from multiple sources (look for store names)
    print(f"Reply preview: {reply[:300]}...")
    
    # Look for Irish supermarket names
    stores = ["Tesco", "Dunnes", "SuperValu", "Lidl", "Aldi"]
    found_stores = []
    for store in stores:
        if store in reply:
            found_stores.append(store)
    
    if found_stores:
        print(f"\n✅ Found prices from Irish retailers: {', '.join(found_stores)}")
    elif "eBay" in reply or "Amazon" in reply:
        print(f"\n❌ ERROR: Still getting eBay/Amazon results instead of Irish groceries!")
    else:
        print(f"\n⚠️  No clear store indicators found in response")
else:
    print("\n❌ ERROR: Tea is NOT being treated as a grocery item!")
    print(f"Reply preview: {data.get('reply', '')[:300]}...")

print("\n" + "="*60)
