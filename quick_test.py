#!/usr/bin/env python3
"""Quick test of admin endpoints"""
import requests
import json

BASE_URL = "http://localhost:8000"

print("\n" + "="*60)
print("ADMIN ENDPOINTS TEST")
print("="*60)

# Test 1: Check current stats
print("\n1️⃣ Checking Catalog Stats...")
try:
    response = requests.get(f"{BASE_URL}/admin/catalog/stats")
    stats = response.json()
    print(f"✅ Status: {response.status_code}")
    print(f"   Total Products: {stats.get('total_products', 0)}")
    print(f"   RAG Ready: {stats.get('rag_ready', False)}")
except Exception as e:
    print(f"❌ Error: {e}")

# Test 2: Upload sample products
print("\n2️⃣ Uploading Sample Products...")
try:
    products = [
        {
            "id": "p1",
            "name": "Samsung Galaxy Z Fold 5",
            "brand": "Samsung",
            "category": "smartphones",
            "attributes": {"type": "foldable", "color": "Phantom Black"},
            "keywords": ["samsung", "galaxy", "foldable"],
            "retailers": ["amazon", "currys"]
        },
        {
            "id": "p2",
            "name": "Sony WH-1000XM5",
            "brand": "Sony",
            "category": "audio",
            "attributes": {"type": "headphones", "color": "Black"},
            "keywords": ["sony", "headphones", "wireless"],
            "retailers": ["amazon", "ebay"]
        }
    ]
    
    json_data = json.dumps(products)
    files = {"file": ("products.json", json_data.encode(), "application/json")}
    response = requests.post(f"{BASE_URL}/admin/upload-catalog", files=files)
    
    result = response.json()
    print(f"✅ Status: {response.status_code}")
    print(f"   Message: {result.get('message', 'OK')}")
    print(f"   Added: {result.get('added', 0)}")
    print(f"   Total Products Now: {result.get('total_products', 0)}")
except Exception as e:
    print(f"❌ Error: {e}")

# Test 3: Check updated stats
print("\n3️⃣ Checking Updated Stats...")
try:
    response = requests.get(f"{BASE_URL}/admin/catalog/stats")
    stats = response.json()
    print(f"✅ Status: {response.status_code}")
    print(f"   Total Products: {stats.get('total_products', 0)}")
    print(f"   Categories: {stats.get('categories', [])}")
    print(f"   Brands: {stats.get('brands', [])}")
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "="*60)
print("✅ ALL TESTS COMPLETE!")
print("="*60 + "\n")
