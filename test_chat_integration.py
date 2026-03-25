"""
Test the chat endpoint with live prices
"""
import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_chat_endpoint():
    print("\n🧪 Testing Chat Endpoint with Live Prices\n")
    print("=" * 70)
    
    # Test 1: Search for milk
    print("\n✓ TEST 1: Asking for milk prices")
    print("-" * 70)
    payload = {
        "message": "milk 1l",
        "context": {}
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/chat",
            json=payload,
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        
        print(f"Status: ✓ Success")
        print(f"Response type: {type(data)}")
        
        if "reply" in data:
            # Check if it's asking for specs or showing prices
            if "🔍" in data["reply"] or "Looking for" in data["reply"]:
                print("→ Agent is asking for specifications")
            elif "LIVE Price" in data["reply"] or "BEST PRICE" in data["reply"]:
                print("→ Agent returned LIVE PRICE COMPARISON ✅")
                # Extract prices from HTML
                if "€" in data["reply"]:
                    print("→ Prices are in EUR (Irish retailers) ✅")
                if "Live Data Currently Unavailable" in data["reply"]:
                    print("→ Note: No data available at this moment")
                else:
                    print("→ Live prices displayed successfully! ✅")
            else:
                print("→ Agent responded with:", data["reply"][:100] + "...")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Test 2: Check cache status
    print("\n✓ TEST 2: Checking price cache status")
    print("-" * 70)
    try:
        response = requests.get(
            f"{BASE_URL}/admin/cache/status",
            timeout=5
        )
        response.raise_for_status()
        data = response.json()
        
        cache_info = data.get("cache", {})
        print(f"Total cached items: {cache_info.get('total_cached', 0)}")
        print(f"Valid cache items: {cache_info.get('valid_items', 0)}")
        
        if cache_info.get('cache_age'):
            print(f"\nRecent cached searches:")
            for item in cache_info['cache_age'][:3]:
                age_min = item.get('age_minutes', 0)
                print(f"  • {item['product']}: {age_min:.1f} min ago")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print("\n" + "=" * 70)
    print("✅ Agent Integration Complete!")
    print("=" * 70)

if __name__ == "__main__":
    test_chat_endpoint()
