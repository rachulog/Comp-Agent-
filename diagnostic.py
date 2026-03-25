"""
Diagnostic script to find what's causing the server to hang
"""
import sys
import os
sys.path.insert(0, 'app')

print("🔍 Diagnostic Check\n")

# Test 1: Import RAG
print("✓ Test 1: Importing RAG module...")
try:
    from rag import RagIndex
    data_path = os.path.join(os.path.dirname(os.path.abspath('app/main.py')), "data", "products.json")
    if os.path.exists(data_path):
        print(f"  File exists: {data_path}")
        rag_index = RagIndex(data_path)
        print(f"  RAG initialized: {rag_index.is_ready}")
    else:
        print(f"  File not found: {data_path}")
except Exception as e:
    print(f"  ❌ Error: {e}")
    import traceback
    traceback.print_exc()

# Test 2: Import price_fetcher
print("\n✓ Test 2: Importing price_fetcher module...")
try:
    from price_fetcher import get_live_prices, get_cache_status
    print("  price_fetcher imported successfully")
except Exception as e:
    print(f"  ❌ Error: {e}")
    import traceback
    traceback.print_exc()

# Test 3: Check templates
print("\n✓ Test 3: Checking template file...")
try:
    template_path = os.path.join(os.path.dirname(os.path.abspath('app/main.py')), "templates", "index.html")
    
    if os.path.exists(template_path):
        print(f"  ✓ Template found at: {template_path}")
    else:
        print(f"  ✗ Template NOT found at: {template_path}")
except Exception as e:
    print(f"  ❌ Error: {e}")

# Test 4: Import FastAPI
print("\n✓ Test 4: Importing FastAPI...")
try:
    from fastapi import FastAPI
    from fastapi import Request
    print("  FastAPI imported successfully")
except Exception as e:
    print(f"  ❌ Error: {e}")

print("\n✅ Diagnostic check complete!")
