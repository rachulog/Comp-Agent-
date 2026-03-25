import requests
import json

url = "http://127.0.0.1:8000/chat"

# Test 1: Simple message
print("Test 1: Sending 'milk' message...")
response = requests.post(url, json={"message": "milk", "context": {}})
print(f"Status: {response.status_code}")
print(f"Response: {response.json()}\n")

# Test 2: Another message
print("Test 2: Sending 'iPhone' message...")
response = requests.post(url, json={"message": "iPhone", "context": {}})
print(f"Status: {response.status_code}")
print(f"Response: {response.json()}\n")
