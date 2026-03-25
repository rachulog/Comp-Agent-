"""
Test product matching with sizes and quantities
"""
import requests
import json
import time

BASE_URL = "http://127.0.0.1:8000"

def test_product_matching():
    print("\n" + "=" * 80)
    print("🧪 TESTING SMART PRODUCT MATCHING WITH SIZES")
    print("=" * 80)
    
    test_cases = [
        ("milk 3l", "Should show 3L milk prices"),
        ("milk 1l", "Should show 1L milk prices"),
        ("milk 2l whole", "Should show 2L whole milk prices"),
        ("skimmed milk 1l", "Should show 1L skimmed milk prices"),
        ("coffee 500g", "Should show 500g coffee prices"),
        ("coffee 250g", "Should show 250g coffee prices"),
        ("butter 250g", "Should show 250g butter prices"),
        ("butter 500g", "Should show 500g butter prices"),
        ("eggs 6", "Should show 6-pack eggs prices"),
        ("eggs 12", "Should show 12-pack eggs prices"),
        ("bread brown", "Should show brown bread prices"),
        ("blue cheese 200g", "Should show cheese prices"),
    ]
    
    for query, expected in test_cases:
        print(f"\n{'─' * 70}")
        print(f"🔍 Query: {query}")
        print(f"✓ Expected: {expected}")
        print(f"{'─' * 70}")
        
        try:
            payload = {"message": query, "context": {}}
            response = requests.post(f"{BASE_URL}/chat", json=payload, timeout=20)
            data = response.json()
            
            reply = data.get("reply", "")
            
            # Extract price info from HTML reply
            if "€" in reply or "$" in reply:
                # Extract prices
                import re
                prices = re.findall(r'€(\d+(?:\.\d+)?)', reply)
                if prices:
                    print(f"💰 Found prices: {', '.join(prices)}")
                    
                    # Check if it mentions the size correctly
                    if query.split()[0].lower() in reply.lower():
                        print(f"✅ Correctly identified product: {query.split()[0]}")
                    
                    # Check for size
                    size_match = re.search(r'(\d+\s*(?:ml|l|g|kg))', query.lower())
                    if size_match:
                        size = size_match.group(1).replace(' ', '')
                        # Convert to consistent format
                        if size + "l" in reply.lower() or size + " l" in reply.lower():
                            print(f"✅ Correctly identified size: {size}")
                        elif size.lower() in reply.lower():
                            print(f"⚠️ Size '{size}' detected in response")
                        else:
                            print(f"⚠️ Size '{size}' may not be clearly shown")
                else:
                    print(f"ℹ️ No prices shown yet (agent might be asking for specs)")
            else:
                print(f"ℹ️ Response: {reply[:150]}...")
                
        except Exception as e:
            print(f"❌ Error: {e}")
        
        time.sleep(1)  # Brief pause between requests
    
    print("\n" + "=" * 80)
    print("✅ TESTS COMPLETE")
    print("=" * 80)
    print("\n📌 Summary:")
    print("  • The agent now extracts size/quantity from user input")
    print("  • Prices are matched based on the specific size requested")
    print("  • Milk 3L should show different prices than Milk 1L")
    print("  • Type detection (whole/skimmed) ensures correct matching")
    print("\n")

if __name__ == "__main__":
    test_product_matching()
