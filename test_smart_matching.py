"""Test smart product matching - should skip unnecessary spec questions"""
import asyncio
import json
import requests

BASE_URL = "http://127.0.0.1:8000"

test_cases = [
    {
        "input": "milk 3l",
        "expected": "should go to price_comparison",
        "description": "Milk 3L - size already specified"
    },
    {
        "input": "coffee 500g",
        "expected": "should go to price_comparison",
        "description": "Coffee 500g - size already specified"
    },
    {
        "input": "eggs 12 pack",
        "expected": "should go to price_comparison", 
        "description": "Eggs 12 pack - quantity already specified"
    },
    {
        "input": "whole milk 1l",
        "expected": "should go to price_comparison",
        "description": "Whole milk 1L - type and size specified"
    },
    {
        "input": "milk",
        "expected": "should ask for Type",
        "description": "Milk - generic, should ask for specs"
    },
]

def test_smart_matching():
    """Test each case"""
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{'='*60}")
        print(f"Test {i}: {test_case['description']}")
        print(f"Input: '{test_case['input']}'")
        print(f"Expected: {test_case['expected']}")
        print('='*60)
        
        try:
            response = requests.post(
                f"{BASE_URL}/chat",
                json={"message": test_case["input"], "context": {}},
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                reply = result.get("reply", "")
                context = result.get("context", {})
                
                print(f"\n📥 Response type: {'asking_for_spec' if context.get('asking_for_spec') else 'price_comparison'}")
                
                # Check if it's asking for specs
                is_asking = context.get('asking_for_spec', False)
                if is_asking:
                    print(f"❓ Still asking for: {context.get('relevant_specs')}")
                    print(f"✓ Pre-filled specs: {context.get('specs')}")
                else:
                    print(f"🎯 WENT TO PRICE COMPARISON!")
                    print(f"✓ Specs captured: {context.get('specs')}")
                
                # Show first 300 chars of reply
                reply_preview = reply[:300].replace("<", " ").replace(">", " ")
                print(f"\n💬 Reply preview: {reply_preview}...")
            else:
                print(f"❌ Error: {response.status_code}")
                print(response.text)
        except Exception as e:
            print(f"❌ Exception: {e}")

if __name__ == "__main__":
    test_smart_matching()
