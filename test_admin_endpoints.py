"""
Test script for admin endpoints
"""
import requests
import json
import os
from pathlib import Path

BASE_URL = "http://localhost:8000"

def test_upload_catalog():
    """Test uploading a new catalog"""
    test_file = Path(__file__).parent / "test_catalog_upload.json"
    
    if not test_file.exists():
        print("❌ Test file not found:", test_file)
        return
    
    with open(test_file, "rb") as f:
        files = {"file": ("test_catalog.json", f, "application/json")}
        response = requests.post(f"{BASE_URL}/admin/upload-catalog", files=files)
    
    print("\n📤 UPLOAD CATALOG TEST")
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(json.dumps(data, indent=2))
    return data

def test_get_stats():
    """Test getting catalog statistics"""
    response = requests.get(f"{BASE_URL}/admin/catalog/stats")
    
    print("\n📊 CATALOG STATS TEST")
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(json.dumps(data, indent=2))
    return data

def test_rebuild_index():
    """Test rebuilding RAG index"""
    response = requests.post(f"{BASE_URL}/admin/rebuild-index")
    
    print("\n🔄 REBUILD INDEX TEST")
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(json.dumps(data, indent=2))
    return data

def test_invalid_json():
    """Test uploading invalid JSON"""
    invalid_data = b"{ invalid json }"
    files = {"file": ("bad.json", invalid_data, "application/json")}
    response = requests.post(f"{BASE_URL}/admin/upload-catalog", files=files)
    
    print("\n⚠️ INVALID JSON TEST (expected error)")
    print(f"Status Code: {response.status_code}")
    print(json.dumps(response.json(), indent=2))

def test_invalid_schema():
    """Test uploading JSON with missing required fields"""
    bad_products = [
        {
            "id": "bad1",
            "name": "Missing Brand"
            # Missing 'brand' and 'category'
        }
    ]
    files = {"file": ("bad_schema.json", json.dumps(bad_products).encode(), "application/json")}
    response = requests.post(f"{BASE_URL}/admin/upload-catalog", files=files)
    
    print("\n⚠️ INVALID SCHEMA TEST (expected error)")
    print(f"Status Code: {response.status_code}")
    print(json.dumps(response.json(), indent=2))

if __name__ == "__main__":
    print("=" * 60)
    print("ADMIN ENDPOINT TESTS")
    print("=" * 60)
    
    try:
        # Run tests in sequence
        test_get_stats()
        test_invalid_json()
        test_invalid_schema()
        test_upload_catalog()
        test_get_stats()  # Check updated stats
        test_rebuild_index()
        test_get_stats()  # Final stats
        
        print("\n" + "=" * 60)
        print("✅ All tests completed!")
        print("=" * 60)
    
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Make sure it's running on http://localhost:8000")
    except Exception as e:
        print(f"❌ Test error: {e}")
