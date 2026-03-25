# Admin Endpoints Documentation

## Overview
Three new admin endpoints have been added to manage the product catalog and RAG index dynamically, without needing code changes or server restart.

---

## 1. **POST /admin/upload-catalog**

### Purpose
Upload a JSON file to update or add products to the knowledge base. The endpoint:
- Validates JSON structure and schema
- Merges new products with existing ones (updates by ID, appends new)
- Creates automatic backups before overwriting
- Rebuilds the RAG FAISS index automatically

### Request Format
```bash
curl -X POST "http://localhost:8000/admin/upload-catalog" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@products.json"
```

Or using Python:
```python
import requests

with open("products.json", "rb") as f:
    files = {"file": ("products.json", f, "application/json")}
    response = requests.post("http://localhost:8000/admin/upload-catalog", files=files)

print(response.json())
```

### JSON Schema
Products must be an **array** with objects following this schema:

```json
[
  {
    "id": "unique_id_string",
    "name": "Product Name",
    "brand": "Brand Name",
    "category": "category_name",
    "attributes": {
      "key1": "value1",
      "key2": "value2"
    },
    "keywords": ["keyword1", "keyword2", "keyword3"],
    "retailers": ["amazon", "currys", "ebay"]
  }
]
```

### Required Fields
- `id` (string or integer): Unique identifier for the product
- `name` (string): Product name
- `brand` (string): Brand/manufacturer
- `category` (string): Product category (e.g., "smartphones", "audio", "furniture")

### Optional Fields
- `attributes` (object): Product specifications (any key-value pairs)
- `keywords` (array of strings): Search keywords for retrieval
- `retailers` (array of strings): Retailers selling this product

### Response Format (Success)
```json
{
  "status": "success",
  "message": "✅ Catalog updated successfully | Added: 5 new products | Updated: 0 existing products",
  "added": 5,
  "updated": 0,
  "skipped": 0,
  "total_products": 15,
  "rag_ready": true,
  "backup_path": "/app/data/products.json.backup.20240115_143022",
  "errors": []
}
```

### Response Format (Error - Invalid JSON)
```json
{
  "status": "error",
  "message": "Invalid JSON: Expecting property name enclosed in double quotes",
  "total_products": 0
}
```
**Status Code:** 400

### Response Format (Error - Missing Fields)
```json
{
  "status": "error",
  "message": "No valid products found. Errors: Product 0: Missing required field: brand; Product 1: Missing required field: category",
  "total_products": 0
}
```
**Status Code:** 400

### Example Use Cases

#### Adding 5 new products
```bash
curl -X POST "http://localhost:8000/admin/upload-catalog" \
  -F "file=@new_products.json"
```

#### Updating existing products (by ID)
If `products.json` already has an `id: "p1"` and you upload a file with `id: "p1"`, it UPDATES that product.

#### Batch import from another system
Export products from external DB as JSON, upload via this endpoint.

---

## 2. **GET /admin/catalog/stats**

### Purpose
Get statistics about the current product catalog without making any changes.

### Request Format
```bash
curl -X GET "http://localhost:8000/admin/catalog/stats"
```

Or using Python:
```python
import requests

response = requests.get("http://localhost:8000/admin/catalog/stats")
print(response.json())
```

### Response Format (Success)
```json
{
  "status": "success",
  "total_products": 15,
  "categories": ["audio", "cosmetics", "furniture", "gaming", "groceries", "smartphones"],
  "brands": ["Apple", "Boots", "Dell", "Ikea", "Loreal", "Nintendo", "Samsung", "Sony", "Wishcare"],
  "retailers": ["amazon", "apple.com", "argos", "boots", "currys", "ebay", "game", "ikea", "samsung.com"],
  "rag_ready": true,
  "file_path": "/app/data/products.json",
  "file_size_kb": 12.5
}
```

### Response Format (Empty Catalog)
When no products exist yet:
```json
{
  "status": "success",
  "total_products": 0,
  "categories": [],
  "brands": [],
  "retailers": [],
  "rag_ready": false
}
```

### Key Information
- **total_products**: Total number of products in catalog
- **categories**: Unique product categories
- **brands**: Unique brand names in catalog
- **retailers**: All retailers from product definitions
- **rag_ready**: Whether the FAISS index is ready for searches
- **file_size_kb**: Size of products.json file in kilobytes

---

## 3. **POST /admin/rebuild-index**

### Purpose
Manually rebuild the RAG FAISS index from current `products.json`. Useful if:
- Index corruption is suspected
- Manual edits were made to products.json
- Want to ensure fresh vectorization

### Request Format
```bash
curl -X POST "http://localhost:8000/admin/rebuild-index"
```

Or using Python:
```python
import requests

response = requests.post("http://localhost:8000/admin/rebuild-index")
print(response.json())
```

### Response Format (Success)
```json
{
  "status": "success",
  "message": "RAG index rebuilt successfully",
  "rag_ready": true
}
```

### Response Format (Error - No File)
```json
{
  "status": "error",
  "message": "No products.json file found"
}
```
**Status Code:** 404

### Response Format (Error - Invalid/Empty Data)
```json
{
  "status": "error",
  "message": "Failed to rebuild index - possibly empty or malformed JSON"
}
```
**Status Code:** 400

---

## Data Backup System

When uploading a catalog, the system automatically:
1. Creates a timestamped backup: `products.json.backup.YYYYMMDD_HHMMSS`
2. Saves to the same directory as products.json
3. Returns backup path in response

Example backup path: `/app/data/products.json.backup.20240115_143022`

---

## Workflow Examples

### Scenario 1: Growing Your Product Database

**Step 1:** Check current status
```bash
curl http://localhost:8000/admin/catalog/stats
```

**Step 2:** Prepare new products in `new_products.json`
```json
[
  {
    "id": "p101",
    "name": "Sony WH-1000XM5",
    "brand": "Sony",
    "category": "audio",
    "keywords": ["headphones", "wireless", "noise-cancelling"],
    "retailers": ["amazon", "currys"]
  }
]
```

**Step 3:** Upload
```bash
curl -X POST http://localhost:8000/admin/upload-catalog \
  -F "file=@new_products.json"
```

**Step 4:** Verify
```bash
curl http://localhost:8000/admin/catalog/stats
```

---

### Scenario 2: Updating an Existing Product

**Original Product:**
```json
{
  "id": "p1",
  "name": "iPhone 15",
  "brand": "Apple",
  "category": "smartphones",
  "attributes": {"storage": "128GB"}
}
```

**Upload Updated Version** (same id "p1"):
```json
[
  {
    "id": "p1",
    "name": "iPhone 15 Pro",
    "brand": "Apple",
    "category": "smartphones",
    "attributes": {
      "storage": "256GB",
      "processor": "A17 Pro",
      "color": "Titanium"
    }
  }
]
```

**Result:** The product with id "p1" gets completely replaced with the new data.

---

### Scenario 3: Bulk Import from Another System

**Export Format (CSV → JSON):**
```bash
# Convert CSV export from another system
python convert_csv_to_json.py --input products.csv --output import.json

# Upload
curl -X POST http://localhost:8000/admin/upload-catalog -F "file=@import.json"
```

---

## Validation Rules

When uploading products, the following validations occur:

| Field | Required | Type | Example |
|-------|----------|------|---------|
| id | ✅ | string \| integer | "p1" or 1 |
| name | ✅ | string | "iPhone 15 Pro" |
| brand | ✅ | string | "Apple" |
| category | ✅ | string | "smartphones" |
| attributes | ❌ | object | {"storage": "256GB"} |
| keywords | ❌ | array | ["iphone", "smartphone"] |
| retailers | ❌ | array | ["amazon", "currys"] |

**Upload Result:** 
- Valid products are added/updated
- Invalid products are **skipped** with error messages
- Partial success returns both added count and error details

---

## Integration with Chat Flow

After uploading new products:

1. **RAG Index Rebuilds Automatically**
   - FAISS vectors updated
   - TF-IDF vectorizer re-fitted
   - Ready for chat immediately

2. **Chat Endpoint Uses Updated Knowledge**
   ```python
   # User: "I want to buy Sony WH-1000XM5"
   # Agent retrieves from updated catalog
   # Suggests relevant specs based on product attributes
   ```

3. **Suggested Questions Change Dynamically**
   ```python
   # Based on newly added products
   # E.g., if you add "color" attribute, 
   # agent will ask about color preference
   ```

---

## Error Handling

| Error Type | Cause | Solution |
|-----------|-------|----------|
| Invalid JSON | Malformed JSON syntax | Check JSON syntax with validator |
| Missing Required Fields | id, name, brand, or category absent | Add all required fields |
| Type Mismatch | id not string/int, name not string, etc. | Ensure correct data types |
| No Valid Products | All products invalid or empty array | Check all products against schema |
| Server Error | Unexpected exception | Check server logs |

---

## Security Notes

⚠️ **Current Implementation**
- No authentication on admin endpoints
- File validation is schema-based only

✅ **For Production Deployment**
- Add API key authentication
- Implement rate limiting
- Validate file size limits (max 10MB)
- Add request signing
- Use HTTPS only
- Log all uploads with user info

---

## Performance

- **Upload Time**: ~100-500ms for 5-100 products (depending on file size)
- **Index Rebuild**: ~50-200ms (in-memory FAISS rebuild)
- **Retrieval**: <10ms per search query after index is ready

---

## Testing

A test script is included: `test_admin_endpoints.py`

Run tests:
```bash
python test_admin_endpoints.py
```

Tests included:
- ✅ Catalog stats retrieval
- ✅ Invalid JSON error handling
- ✅ Schema validation
- ✅ Successful upload and merge
- ✅ Index rebuild
- ✅ Final stats verification
