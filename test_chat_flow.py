"""Test full chat flow with smart product matching"""
import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_full_flow():
    """Test the complete conversational flow"""
    
    print("\n" + "="*70)
    print("FULL CHAT FLOW TEST: milk 3l price comparison")
    print("="*70 + "\n")
    
    # First turn: User enters "milk 3l"
    print("📝 User: milk 3l whitemilk")
    response = requests.post(
        f"{BASE_URL}/chat",
        json={"message": "milk 3l whole", "context": {}},
        timeout=10
    )
    
    if response.status_code == 200:
        result = response.json()
        context = result.get("context", {})
        reply = result.get("reply", "")
        
        print(f"\n🤖 Agent response:")
        print(f"   Context: {json.dumps(context, indent=2)}")
        
        # Check if we got price comparison or asking for specs
        if context.get('asking_for_spec'):
            print(f"\n⚠️  Agent is still asking for specs")
            print(f"   Remaining specs: {context.get('relevant_specs')}")
            print(f"   Pre-filled: {context.get('specs')}")
            reply_text = reply.replace("<", " ").replace(">", " ")
            print(f"\n   Message: {reply_text[:200]}...")
        else:
            print(f"\n✅ Agent went to price comparison!")
            print(f"   Captured specs: {context.get('specs')}")
            # Extract first few lines
            lines = reply.split('\n')[:5]
            for line in lines:
                clean = line.replace("<", " ").replace(">", " ").replace("&", " ").strip()
                if clean and len(clean) > 10:
                    print(f"   {clean[:80]}")
    else:
        print(f"❌ Error: {response.status_code}")
    
    print("\n" + "="*70)

if __name__ == "__main__":
    test_full_flow()
