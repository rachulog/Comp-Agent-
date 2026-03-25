#!/usr/bin/env python3
"""
Quick Start Guide for Admin Endpoints
A practical guide to managing your shopping agent's product catalog
"""

def print_guide():
    guide = """
╔═══════════════════════════════════════════════════════════════════════════╗
║                   ADMIN ENDPOINTS QUICK START GUIDE                       ║
╚═══════════════════════════════════════════════════════════════════════════╝

🎯 WHAT YOU CAN DO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. 📤 UPLOAD NEW PRODUCTS (without restarting server)
2. 📊 CHECK CATALOG STATISTICS (products, brands, categories)
3. 🔄 REBUILD RAG INDEX (if needed)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📤 UPLOAD PRODUCTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Create a products.json file:
┌─────────────────────────────────────────────────────────────────────────────┐
│ [                                                                           │
│   {                                                                         │
│     "id": "laptop-1",                                                        │
│     "name": "MacBook Pro 16-inch",                                          │
│     "brand": "Apple",                                                       │
│     "category": "laptops",                                                  │
│     "attributes": {                                                         │
│       "processor": "M3 Max",                                                │
│       "ram": "36GB",                                                        │
│       "storage": "1TB",                                                     │
│       "color": "Space Gray"                                                 │
│     },                                                                      │
│     "keywords": ["apple", "macbook", "pro", "laptop", "m3"],              │
│     "retailers": ["apple.com", "currys", "amazon"]                          │
│   },                                                                        │
│   {                                                                         │
│     "id": "earbuds-1",                                                      │
│     "name": "Samsung Galaxy Buds2 Pro",                                     │
│     "brand": "Samsung",                                                     │
│     "category": "audio",                                                    │
│     "attributes": {                                                         │
│       "type": "True Wireless Earbuds",                                      │
│       "color": "Black"                                                      │
│     },                                                                      │
│     "keywords": ["samsung", "galaxy", "earbuds", "wireless"],              │
│     "retailers": ["amazon", "currys"]                                       │
│   }                                                                         │
│ ]                                                                           │
└─────────────────────────────────────────────────────────────────────────────┘

REQUIRED FIELDS:
  ✓ id (string or number) - Unique identifier
  ✓ name (string) - Product name  
  ✓ brand (string) - Brand/manufacturer
  ✓ category (string) - Category name

OPTIONAL FIELDS:
  ○ attributes (object) - Any product specifications
  ○ keywords (array) - Search keywords
  ○ retailers (array) - Where to buy

Step 2: Send upload request (Python):
┌─────────────────────────────────────────────────────────────────────────────┐
│ import requests                                                              │
│                                                                             │
│ with open("products.json", "rb") as f:                                     │
│     files = {"file": ("products.json", f, "application/json")}             │
│     response = requests.post(                                              │
│         "http://localhost:8000/admin/upload-catalog",                      │
│         files=files                                                        │
│     )                                                                       │
│     print(response.json())                                                 │
│                                                                             │
│ # Example response:                                                        │
│ # {                                                                        │
│ #   "status": "success",                                                  │
│ #   "message": "✅ Catalog updated | Added: 2 new products",             │
│ #   "added": 2,                                                           │
│ #   "updated": 0,                                                         │
│ #   "skipped": 0,                                                         │
│ #   "total_products": 12,                                                 │
│ #   "rag_ready": true,                                                    │
│ #   "backup_path": "/app/data/products.json.backup.20240115_143022"     │
│ # }                                                                        │
└─────────────────────────────────────────────────────────────────────────────┘

Step 2 Alternative: Send upload request (cURL):
┌─────────────────────────────────────────────────────────────────────────────┐
│ curl -X POST http://localhost:8000/admin/upload-catalog \\                │
│   -F "file=@products.json"                                                │
└─────────────────────────────────────────────────────────────────────────────┘

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 CHECK CATALOG STATS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Python:
┌─────────────────────────────────────────────────────────────────────────────┐
│ import requests                                                              │
│                                                                             │
│ response = requests.get("http://localhost:8000/admin/catalog/stats")       │
│ stats = response.json()                                                    │
│                                                                             │
│ print(f"📦 Total products: {stats['total_products']}")                     │
│ print(f"📁 Categories: {', '.join(stats['categories'])}")                  │
│ print(f"🏷️  Brands: {', '.join(stats['brands'])}")                          │
│ print(f"🛒 Retailers: {', '.join(stats['retailers'])}")                     │
│ print(f"✅ RAG Ready: {stats['rag_ready']}")                                │
└─────────────────────────────────────────────────────────────────────────────┘

cURL:
┌─────────────────────────────────────────────────────────────────────────────┐
│ curl http://localhost:8000/admin/catalog/stats | jq '.'                   │
└─────────────────────────────────────────────────────────────────────────────┘

Output Example:
┌─────────────────────────────────────────────────────────────────────────────┐
│ {                                                                            │
│   "status": "success",                                                      │
│   "total_products": 12,                                                     │
│   "categories": ["audio", "laptops", "smartphones", "furniture"],           │
│   "brands": ["Apple", "Samsung", "Sony", "Ikea", "Dell"],                  │
│   "retailers": ["amazon", "apple.com", "currys", "ebay"],                  │
│   "rag_ready": true,                                                        │
│   "file_path": "/app/data/products.json",                                  │
│   "file_size_kb": 8.3                                                       │
│ }                                                                            │
└─────────────────────────────────────────────────────────────────────────────┘

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔄 REBUILD RAG INDEX
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

When to use:
  • After manual edits to products.json
  • If search results seem incorrect
  • To ensure fresh vectorization

Python:
┌─────────────────────────────────────────────────────────────────────────────┐
│ import requests                                                              │
│                                                                             │
│ response = requests.post("http://localhost:8000/admin/rebuild-index")      │
│ result = response.json()                                                   │
│                                                                             │
│ if result['status'] == 'success':                                         │
│     print("✅ RAG index rebuilt successfully")                              │
│ else:                                                                       │
│     print(f"❌ Error: {result['message']}")                                │
└─────────────────────────────────────────────────────────────────────────────┘

cURL:
┌─────────────────────────────────────────────────────────────────────────────┐
│ curl -X POST http://localhost:8000/admin/rebuild-index                     │
└─────────────────────────────────────────────────────────────────────────────┘

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔄 WORKFLOW: GROW YOUR CATALOG
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Day 1: Check current catalog
  curl http://localhost:8000/admin/catalog/stats

Day 2-5: Add more products weekly
  curl -X POST http://localhost:8000/admin/upload-catalog \\
    -F "file=@week2_products.json"

Each time: Chat agent automatically has access to new products!
  User: "I want to buy Samsung Galaxy Z Fold 5"
  Agent: [Uses updated catalog] "What color preference?" ✅

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

❌ COMMON ERRORS & SOLUTIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Error: "Invalid JSON"
Solution: Check your JSON syntax. Use an online validator:
  https://jsonlint.com/

Error: "Missing required field: brand"
Solution: Ensure ALL products have: id, name, brand, category
  ✓ id (required)
  ✓ name (required)
  ✓ brand (required)
  ✓ category (required)
  ○ attributes (optional)
  ○ keywords (optional)
  ○ retailers (optional)

Error: "No products.json file found"
Solution: Upload products first via /admin/upload-catalog

Error: Connection refused (port 8000)
Solution: Make sure server is running:
  cd app/
  python -m uvicorn main:app --reload

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📚 SCHEMA REFERENCE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MINIMAL (required only):
{
  "id": "p1",
  "name": "Product Name",
  "brand": "Brand",
  "category": "category"
}

RECOMMENDED (with specs):
{
  "id": "p1",
  "name": "MacBook Pro 16-inch M3",
  "brand": "Apple",
  "category": "laptops",
  "attributes": {
    "processor": "M3 Max",
    "ram": "36GB",
    "storage": "1TB"
  },
  "keywords": ["apple", "mac", "pro", "laptop"],
  "retailers": ["apple.com", "amazon"]
}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 PRO TIPS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Tip 1: Use consistent categories across products
  Good: "smartphones", "audio", "laptops"
  Bad: "phones", "sound", "computers" (inconsistent)

Tip 2: Add multiple keywords for better search
  Good: ["iphone", "apple", "smartphone", "15", "pro"]
  Better: Matches user queries like "iphone 15 pro"

Tip 3: List accurate retailers
  Good: ["amazon", "currys", "apple.com"]
  Impact: Agent knows where to search and add to cart

Tip 4: Include key attributes
  Good: {"color": "Black", "storage": "256GB"}
  Impact: Agent asks about these specs automatically

Tip 5: Test uploads with small batches first
  Good: Upload 5 products → test chat → upload 5 more
  Risk: Don't upload 100 untested products at once

Tip 6: Update products by reusing their ID
  Original: {"id": "p1", "name": "iPhone 15", ...}
  Updated: {"id": "p1", "name": "iPhone 15 Pro", ...} ← Same ID
  Result: Product p1 is completely replaced

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📖 MORE INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

For detailed API documentation:
  → See ADMIN_ENDPOINTS.md

For testing the endpoints:
  → Run: python test_admin_endpoints.py

For implementation details:
  → See app/main.py (lines 827-1046)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Happy uploading! 🚀

"""
    print(guide)

if __name__ == "__main__":
    print_guide()
