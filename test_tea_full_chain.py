#!/usr/bin/env python3
"""Test that tea now searches Irish grocery retailers with full spec chain"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

print("\n" + "="*60)
print("TESTING TEA SEARCH - FULL CHAIN")
print("="*60)

# Test 1: Search for "tea"
print("\nStep 1: Searching for 'tea'...\n")
response = requests.post(f"{BASE_URL}/chat", json={"message": "tea"})
data = response.json()
context = data.get("context", {})

print(f"✓ Category: {context.get('product_category')}")
print(f"✓ Asking for spec: {context.get('asking_for_spec')}")

# Step 2: Answer first spec (type)
print("\nStep 2: Answering 'black'...\n")
response2 = requests.post(f"{BASE_URL}/chat", json={
    "message": "black",
    "context": context
})
data2 = response2.json()
context2 = data2.get("context", {})
print(f"✓ Current spec index: {context2.get('current_spec_index')}")
print(f"✓ Still asking for spec: {context2.get('asking_for_spec')}")

# Step 3: Answer second spec (size) or skip
print("\nStep 3: Answering with '100g'...\n")
response3 = requests.post(f"{BASE_URL}/chat", json={
    "message": "100g",
    "context": context2
})
data3 = response3.json()
reply = data3.get("reply", "")
print(f"✓ Got {len(reply)} chars of response")

# Check for grocery stores or prices
print("\n" + "="*60)
print("CHECKING FOR IRELAND GROCERY STORES...")
print("="*60)

stores = ["Tesco", "Dunnes", "SuperValu", "Lidl", "Aldi"]
found_stores = []
for store in stores:
    if store in reply:
        found_stores.append(store)
        print(f"✅ Found {store}")

if not found_stores:
    print("⚠️ No Irish stores found, checking what we got...")
    if "eBay" in reply or "Amazon" in reply:
        print("❌ ERROR: Still getting eBay/Amazon results!")
    if "€" in reply:
        print("✓ Got pricing (€) - likely grocery")
    if "LIVE Price" in reply or "price" in reply.lower():
        print("✓ Got price comparison response")

print(f"\nReply preview:\n{reply[:500]}...\n")
