#!/usr/bin/env python3
"""Quick test to verify messages are visible and working"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

print("\n" + "="*60)
print("TESTING MESSAGE VISIBILITY")
print("="*60)

# Test 1: Send a simple message
print("\nTest 1: Sending 'milk' message...\n")
response = requests.post(f"{BASE_URL}/chat", json={"message": "milk"})
data = response.json()
print(f"Status: {response.status_code}")

reply = data.get("reply", "")
print(f"Reply length: {len(reply)} chars")

# Check if it's HTML (should be formatted)
if "<div" in reply or "<p" in reply:
    print("✅ Reply is HTML formatted (visible in UI)")
else:
    print(f"Reply: {reply[:100]}...")

# Check context
context = data.get("context", {})
if context:
    print(f"✅ Context preserved: {list(context.keys())}")

print("\n" + "="*60)
print("Try typing in the browser now - messages should appear!")
print("="*60 + "\n")
