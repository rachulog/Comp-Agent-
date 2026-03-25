from fastapi import FastAPI, Request, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import os
import sys
import requests
from bs4 import BeautifulSoup
import re
import time
from urllib.parse import urlparse, quote
import threading
import json
import shutil
from datetime import datetime
import asyncio
from typing import List, Dict

# Add app directory to path for relative imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rag import RagIndex
from price_fetcher import get_live_prices, get_cache_status, PRICE_CACHE
from cart_automation import CartAutomation

# Setup - use absolute paths based on script location
APP_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(APP_DIR, "templates"))
app = FastAPI()

RAG_DATA_PATH = os.path.join(APP_DIR, "data", "products.json")
rag_index = RagIndex(RAG_DATA_PATH)

# Mount static files
app.mount("/static", StaticFiles(directory=os.path.join(APP_DIR, "static")), name="static")

RETAILER_URLS = {
    "amazon": "https://www.amazon.com/s?k=",
    "ebay": "https://www.ebay.com/sch/i.html?_nkw=",
    "currys": "https://www.currys.ie/",
    "tesco": "https://www.tesco.ie/",
    "dunnes": "https://www.dunnesstores.com/",
    "supervalu": "https://www.supervalu.ie/",
    "lidl": "https://www.lidl.ie/",
    "aldi": "https://www.aldi.ie/",
}

SCRAPE_WEBSITES = {"amazon", "ebay", "currys", "tesco", "boots"}

# Smart retailer mapping: Which retailers ACTUALLY sell which product categories
RETAILER_MAPPING = {
    # Electronics - Amazon, eBay, Currys (electronics specialists)
    "phone": ["amazon", "ebay", "currys"],
    "laptop": ["amazon", "ebay", "currys"],
    "monitor": ["amazon", "ebay", "currys"],
    "tablet": ["amazon", "ebay", "currys"],
    "headphone": ["amazon", "ebay", "currys"],
    "camera": ["amazon", "ebay", "currys"],
    "watch": ["amazon", "ebay", "currys"],
    
    # Clothing & Fashion - Amazon, eBay (online retailers)
    "shoe": ["amazon", "ebay"],
    "shirt": ["amazon", "ebay"],
    "jeans": ["amazon", "ebay"],
    "dress": ["amazon", "ebay"],
    "jacket": ["amazon", "ebay"],
    "hat": ["amazon", "ebay"],
    "serum": ["amazon", "ebay", "boots"],
    
    # Groceries & Food - MULTIPLE SUPERMARKETS (not pharmacy!)
    "bread": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "milk": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "cheese": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "chocolate": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "coffee": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "cereal": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "butter": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "eggs": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "yogurt": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "snack": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "chips": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    "pringles": ["tesco", "dunnes", "supervalu", "lidl", "aldi"],
    
    # Home & Kitchen - Amazon, eBay, Currys
    "microwave": ["amazon", "ebay", "currys"],
    "blender": ["amazon", "ebay", "currys"],
    "coffee_maker": ["amazon", "ebay", "currys"],
    "pillow": ["amazon", "ebay"],
    "mattress": ["amazon", "ebay"],
    "towel": ["amazon", "ebay"],
    
    # Books - Amazon, eBay
    "book": ["amazon", "ebay"],
    
    # Sports - Amazon, eBay
    "bicycle": ["amazon", "ebay"],
    "tennis_racket": ["amazon", "ebay"],
    "running_shoe": ["amazon", "ebay"],
}

# Product Intelligence: What specs matter for each product category
PRODUCT_INTELLIGENCE = {
    # Electronics
    "phone": {"specs": ["model", "storage", "color"], "questions": {"model": "What model? (e.g., iPhone 15, Galaxy S24)", "storage": "Storage capacity? (e.g., 128GB, 256GB)", "color": "Preferred color?"}},
    "laptop": {"specs": ["model", "storage", "ram", "color"], "questions": {"model": "What model? (e.g., MacBook Pro, ThinkPad)", "storage": "Storage? (e.g., 256GB SSD, 512GB)", "ram": "RAM? (e.g., 8GB, 16GB)", "color": "Color preference?"}},
    "monitor": {"specs": ["size", "resolution"], "questions": {"size": "Screen size? (e.g., 27\", 34\")", "resolution": "Resolution? (e.g., 1080p, 4K)"}},
    "tablet": {"specs": ["model", "storage"], "questions": {"model": "What model? (e.g., iPad Pro, Galaxy Tab)", "storage": "Storage? (e.g., 128GB, 256GB)"}},
    "headphone": {"specs": ["type", "color"], "questions": {"type": "Type? (e.g., Over-ear, In-ear, Wireless)", "color": "Color?"}},
    "camera": {"specs": ["type", "megapixel"], "questions": {"type": "Type? (e.g., DSLR, Mirrorless, Compact)", "megapixel": "Megapixels? (e.g., 24MP, 48MP)"}},
    "watch": {"specs": ["model"], "questions": {"model": "What model? (e.g., Apple Watch Series 9, Galaxy Watch)"}},
    
    # Clothing & Fashion
    "shoe": {"specs": ["size", "color"], "questions": {"size": "Shoe size?", "color": "Preferred color?"}},
    "shirt": {"specs": ["size", "color"], "questions": {"size": "Size? (e.g., S, M, L, XL)", "color": "Color?"}},
    "jeans": {"specs": ["size", "color", "fit"], "questions": {"size": "Size?", "color": "Color?", "fit": "Fit type? (e.g., slim, regular, relaxed)"}},
    "dress": {"specs": ["size", "color"], "questions": {"size": "Size?", "color": "Color?"}},
    "jacket": {"specs": ["size", "color"], "questions": {"size": "Size?", "color": "Color?"}},
    "hat": {"specs": ["size", "color"], "questions": {"size": "Size?", "color": "Style/Color?"}},
    "serum": {
        "specs": ["type", "brand", "size"],
        "questions": {
            "type": "What type of serum do you want? (e.g., Anti-frizz, Hair growth, Repair, Shine)",
            "brand": "Which brand do you want? (e.g., Wishcare, Loreal, Minimalist)",
            "size": "What size? (e.g., 50ml, 100ml)"
        }
    },
    
    # Food & Groceries
    "bread": {"specs": ["type"], "questions": {"type": "Type? (e.g., White, Whole Wheat, Rye, Sourdough)"}},
    "milk": {"specs": ["type", "size"], "questions": {"type": "Type? (e.g., Whole, Skimmed, Semi-Skimmed, Oat)", "size": "Size? (e.g., 1L, 2L)"}},
    "cheese": {"specs": ["type"], "questions": {"type": "Type? (e.g., Cheddar, Mozzarella, Parmesan)"}},
    "chocolate": {"specs": ["type"], "questions": {"type": "Type? (e.g., Dark, Milk, White)"}},
    "coffee": {"specs": ["type", "size"], "questions": {"type": "Type? (e.g., Arabica, Robusta, Blend)", "size": "Package size? (e.g., 250g, 1kg)"}},
    "cereal": {"specs": ["type"], "questions": {"type": "Brand/Type? (e.g., Cheerios, Cornflakes)"}},
    "eggs": {"specs": ["quantity"], "questions": {"quantity": "Pack size? (e.g., 6, 12)"}},
    "butter": {"specs": ["type", "size"], "questions": {"type": "Type? (e.g., Salted, Unsalted)", "size": "Size? (e.g., 250g, 500g)"}},
    "yogurt": {"specs": ["type"], "questions": {"type": "Type? (e.g., Plain, Greek, Fruit)"}},
    "snack": {"specs": ["type", "size"], "questions": {"type": "Type/flavour? (e.g., BBQ, Sour Cream, Original)", "size": "Pack size? (e.g., 165g, 200g)"}},
    "tea": {"specs": ["type", "size"], "questions": {"type": "Type? (e.g., Black, Green, Herbal)", "size": "Pack size? (e.g., 20 bags, 100g)"}},
    "juice": {"specs": ["type", "size"], "questions": {"type": "Type? (e.g., Orange, Apple, Tropical)", "size": "Size? (e.g., 1L, 2L)"}},
    "pasta": {"specs": ["type"], "questions": {"type": "Type? (e.g., Spaghetti, Penne, Fusilli)"}},
    "rice": {"specs": ["type"], "questions": {"type": "Type? (e.g., Basmati, Jasmine, Brown)"}},
    "sugar": {"specs": ["size"], "questions": {"size": "Pack size? (e.g., 500g, 1kg)"}},
    "flour": {"specs": ["size"], "questions": {"size": "Pack size? (e.g., 1kg, 2kg)"}},
    "oil": {"specs": ["type", "size"], "questions": {"type": "Type? (e.g., Olive, Sunflower, Coconut)", "size": "Size? (e.g., 500ml, 1L)"}},
    "water": {"specs": ["size"], "questions": {"size": "Size? (e.g., 500ml, 2L)"}},
    "soda": {"specs": ["type", "size"], "questions": {"type": "Type? (e.g., Cola, Lemon, Orange)", "size": "Size? (e.g., 330ml, 2L)"}},
    "beer": {"specs": ["type", "size"], "questions": {"type": "Type/Brand?", "size": "Size? (e.g., 330ml, 500ml)"}},
    "wine": {"specs": ["type"], "questions": {"type": "Type? (e.g., Red, White, Rosé)"}},
    
    # Home & Kitchen
    "microwave": {"specs": ["capacity"], "questions": {"capacity": "Capacity? (e.g., 20L, 30L)"}},
    "blender": {"specs": ["capacity"], "questions": {"capacity": "Capacity? (e.g., 1.5L, 2L)"}},
    "coffee_maker": {"specs": ["capacity", "type"], "questions": {"capacity": "Capacity? (e.g., 6-cup, 12-cup)", "type": "Type? (e.g., Drip, Espresso)"}},
    "pillow": {"specs": ["size", "material"], "questions": {"size": "Size? (e.g., Standard, Queen, King)", "material": "Material? (e.g., Memory Foam, Down)"}},
    "mattress": {"specs": ["size", "firmness"], "questions": {"size": "Size? (e.g., Twin, Queen, King)", "firmness": "Firmness? (e.g., Soft, Medium, Firm)"}},
    "towel": {"specs": ["color", "size"], "questions": {"color": "Color?", "size": "Size? (e.g., Hand, Bath)"}},
    
    # Books
    "book": {"specs": ["author", "format"], "questions": {"author": "Author/Title?", "format": "Format? (e.g., Paperback, Hardcover, eBook)"}},
    
    # Sports
    "bicycle": {"specs": ["type", "size"], "questions": {"type": "Type? (e.g., Road, Mountain, Hybrid)", "size": "Frame size? (e.g., Small, Medium, Large)"}},
    "tennis_racket": {"specs": ["weight"], "questions": {"weight": "Weight? (e.g., 250g, 300g)"}},
    "running_shoe": {"specs": ["size", "color", "type"], "questions": {"size": "Size?", "color": "Color?", "type": "Type? (e.g., Road, Trail)"}},
}

def identify_product_category(product_name: str) -> str:
    """Identify the product category from the product name"""
    product_name_lower = product_name.lower()

    # Explicit snack keywords (avoid routing to electronics/general stores)
    snack_keywords = ["pringles", "chips", "crisps", "snack"]
    if any(k in product_name_lower for k in snack_keywords):
        return "snack"
    
    # Check for direct matches in our intelligence database
    for category in PRODUCT_INTELLIGENCE.keys():
        if category in product_name_lower or category.replace("_", " ") in product_name_lower:
            return category
    
    # Try RAG to identify category
    try:
        if rag_index.is_ready:
            results = rag_index.search(product_name, top_k=1)
            if results:
                category = results[0].get("category", "").lower()
                for intel_category in PRODUCT_INTELLIGENCE.keys():
                    if intel_category in category or category in intel_category:
                        return intel_category
    except:
        pass
    
    # If no match, ask for general specs
    return "general"

def get_relevant_specs(category: str) -> dict:
    """Get relevant specs and questions for a product category"""
    if category in PRODUCT_INTELLIGENCE:
        return PRODUCT_INTELLIGENCE[category]
    else:
        # Default for unknown products
        return {
            "specs": ["type", "brand", "model", "size", "color"],
            "questions": {
                "type": "What type do you want? (type 'skip' if not applicable)",
                "brand": "Which brand do you prefer? (type 'skip' if not applicable)",
                "model": "Any specific model/version? (type 'skip' if not applicable)",
                "size": "What size/capacity? (type 'skip' if not applicable)",
                "color": "Any color preference? (type 'skip' if not applicable)",
            }
        }

def get_relevant_retailers(category: str) -> list:
    """Get the right retailers for each product category"""
    if category in RETAILER_MAPPING:
        retailers = RETAILER_MAPPING[category]
        print(f"🏪 For {category}, checking retailers: {retailers}")
        return retailers
    else:
        # Default: try all retailers
        return ["amazon", "ebay", "currys", "tesco", "boots"]


def normalize_retailer_name(name: str) -> str:
    """Normalize retailer/source names to canonical IDs used across the app."""
    if not name:
        return ""

    cleaned = re.sub(r"[^a-z0-9]+", "", name.lower().strip())
    alias_map = {
        "amazon": "amazon",
        "amazonuk": "amazon",
        "amazonie": "amazon",
        "ebay": "ebay",
        "ebayie": "ebay",
        "currys": "currys",
        "currysie": "currys",
        "tesco": "tesco",
        "dunnes": "dunnes",
        "dunnesstores": "dunnes",
        "supervalu": "supervalu",
        "supervalue": "supervalu",
        "lidl": "lidl",
        "aldi": "aldi",
        "boots": "boots",
    }
    return alias_map.get(cleaned, cleaned)


def parse_requested_websites(user_message: str) -> list:
    """Parse user-provided website list into canonical retailer IDs."""
    raw_parts = re.split(r"[,/;|]", user_message)
    if len(raw_parts) == 1:
        raw_parts = user_message.split()

    websites = []
    for part in raw_parts:
        normalized = normalize_retailer_name(part)
        if normalized in RETAILER_URLS and normalized not in websites:
            websites.append(normalized)

    return websites


def build_retailer_search_url(retailer: str, query: str) -> str:
    """Build retailer-specific search URL for a free-text query."""
    encoded = quote(query or "")
    retailer_id = normalize_retailer_name(retailer)

    search_urls = {
        "amazon": f"https://www.amazon.co.uk/s?k={encoded}",
        "ebay": f"https://www.ebay.ie/sch/i.html?_nkw={encoded}",
        "currys": f"https://www.currys.ie/ieen/search-keywords/{encoded}/",
        "tesco": f"https://www.tesco.com/groceries/en-IE/search?query={encoded}",
        "dunnes": f"https://www.dunnesstores.com/search?query={encoded}",
        "supervalu": f"https://shop.supervalu.ie/shopping/search?query={encoded}",
        "lidl": f"https://www.lidl.ie/search?q={encoded}",
        "aldi": f"https://www.aldi.ie/search?text={encoded}",
        "boots": f"https://www.boots.ie/sitesearch?searchTerm={encoded}",
    }

    return search_urls.get(retailer_id, f"https://www.google.com/search?q={encoded}")

def match_price_from_reference(product_name: str, prices_dict: dict) -> float:
    """Smart matching of product name to reference price - now with size awareness"""
    product_lower = product_name.lower().strip()
    
    # Extract size/quantity from product name
    size_patterns = {
        r'(\d+)\s*ml': 'ml',
        r'(\d+)\s*l\b': 'l',
        r'(\d+)\s*kg': 'kg',
        r'(\d+)\s*g\b': 'g',
        r'(\d+)\s*pack': 'pack',
    }
    
    extracted_size = None
    for pattern, unit in size_patterns.items():
        match = re.search(pattern, product_lower)
        if match:
            extracted_size = match.group(0).lower()
            break
    
    # Clean the product name for matching
    cleaned_product = re.sub(r'\d+\s*(ml|l|kg|g|pack)', '', product_lower).strip()
    
    # Try exact matches first
    if product_lower in prices_dict:
        return prices_dict[product_lower]
    
    # Match with size information
    if extracted_size:
        # Try to find matching products with the same size
        for key, price in prices_dict.items():
            if cleaned_product in key and extracted_size in key:
                print(f"✓ Size-aware match: '{extracted_size}' in '{key}'")
                return price
    
    # Try partial matches without size consideration
    for key, price in prices_dict.items():
        if key in product_lower or product_lower in key:
            return price
    
    # Try matching main keywords
    keywords = product_lower.split()
    for key, price in prices_dict.items():
        key_words = key.split()
        if any(kw in key for kw in keywords if len(kw) > 3):
            return price
    
    return None

def extract_product_params(user_message: str) -> dict:
    """Extract product parameters like size, quantity, type from user message"""
    message_lower = user_message.lower()
    params = {
        "size": None,
        "quantity": None,
        "type": None,
        "color": None,
        "brand": None,
        "enhanced_query": user_message
    }
    
    # Size extraction (ml, l, g, kg)
    size_match = re.search(r'(\d+(?:\.\d+)?)\s*(ml|l\b|g\b|kg)', message_lower)
    if size_match:
        params["size"] = size_match.group(0).lower()
        print(f"📏 Detected size: {params['size']}")

    # Clothing size extraction (XS/S/M/L/XL or numeric sizes)
    if not params["size"]:
        clothing_size_match = re.search(r'\b(xxs|xs|s|m|l|xl|xxl|xxxl|\d{1,2})\b', message_lower)
        if clothing_size_match:
            params["size"] = clothing_size_match.group(1).upper()
            print(f"👕 Detected clothing size: {params['size']}")
    
    # Quantity extraction for packaged items (e.g., 6, 12)
    if 'eggs' in message_lower or 'pack' in message_lower or 'box' in message_lower:
        qty_match = re.search(r'(\d+)\s*(pack|box|carton)', message_lower)
        if qty_match:
            params["quantity"] = qty_match.group(0).lower()
            print(f"📦 Detected quantity: {params['quantity']}")
    
    # Type extraction (whole, skimmed, oat, semi-skimmed, etc.)
    type_keywords = {
        'milk': ['whole', 'skimmed', 'semi-skimmed', 'oat', 'almond', 'lactose-free'],
        'cheese': ['cheddar', 'mozzarella', 'parmesan', 'brie', 'camembert'],
        'bread': ['white', 'brown', 'sourdough', 'wholemeal', 'rye', 'multigrain'],
        'coffee': ['arabica', 'robusta', 'blend', 'instant', 'ground'],
        'chocolate': ['milk', 'dark', 'white'],
        'butter': ['salted', 'unsalted'],
        'yogurt': ['plain', 'greek', 'fruit', 'natural'],
        'chips': ['bbq', 'barbecue', 'sour cream', 'original', 'cheese', 'onion', 'salt and vinegar'],
        'pringles': ['bbq', 'barbecue', 'sour cream', 'original', 'cheese', 'onion', 'salt and vinegar'],
        'serum': ['anti-frizz', 'hair growth', 'repair', 'shine', 'smoothening', 'hydrating'],
    }
    
    for category, types in type_keywords.items():
        if category in message_lower:
            for type_option in types:
                if type_option in message_lower:
                    params["type"] = type_option
                    print(f"🏷️ Detected type: {params['type']}")
                    break

    # Brand extraction
    brand_keywords = ['wishcare', 'loreal', 'minimalist', 'the ordinary', 'tresemme', 'dove']
    for brand in brand_keywords:
        if re.search(rf'\b{re.escape(brand)}\b', message_lower):
            params["brand"] = brand
            print(f"🏢 Detected brand: {params['brand']}")
            break

    # Color extraction for clothing/general products
    color_keywords = [
        'black', 'white', 'red', 'blue', 'green', 'yellow', 'pink', 'purple',
        'orange', 'brown', 'grey', 'gray', 'navy', 'beige', 'cream', 'maroon'
    ]
    for color in color_keywords:
        if re.search(rf'\b{re.escape(color)}\b', message_lower):
            params["color"] = color
            print(f"🎨 Detected color: {params['color']}")
            break
    
    # Build enhanced query with all parameters
    if params["size"] or params["quantity"] or params["type"] or params["color"] or params["brand"]:
        query_parts = [user_message]
        if params["type"]:
            query_parts.append(params["type"])
        if params["brand"]:
            query_parts.append(params["brand"])
        if params["size"]:
            query_parts.append(params["size"])
        if params["color"]:
            query_parts.append(params["color"])
        params["enhanced_query"] = " ".join(query_parts)
        print(f"🔍 Enhanced query: {params['enhanced_query']}")
    
    return params

def scrape_prices_from_website(product_name, website, specs):
    """Scrape LIVE prices from specific website OR use realistic reference data"""
    try:
        search_query = f"{product_name}"
        if specs:
            search_query += " " + " ".join(specs.values())
        
        url = RETAILER_URLS.get(website, "") + quote(search_query)
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        print(f"🔍 Fetching {website}: {url}")
        response = requests.get(url, headers=headers, timeout=8)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")
        
        results = []
        
        # Amazon scraping
        if website == "amazon":
            for item in soup.select('div[data-component-type="s-search-result"]')[:3]:
                try:
                    name_elem = item.select_one('h2 a span')
                    price_elem = item.select_one('span.a-price-whole')
                    link_elem = item.select_one('h2 a')
                    
                    if name_elem and price_elem and link_elem:
                        name = name_elem.get_text().strip()
                        price_text = price_elem.get_text().strip()
                        link = "https://www.amazon.com" + link_elem.get('href', '')
                        
                        price_num = float(re.sub(r'[^\d.]', '', price_text) or '0')
                        if price_num > 0:
                            results.append({
                                "name": name[:60],
                                "price": f"€{price_num:.2f}",
                                "price_num": price_num,
                                "link": link,
                                "source": "Amazon",
                                "website": website,
                                "live": True
                            })
                except:
                    continue
        
        # eBay scraping
        elif website == "ebay":
            for item in soup.select('div.s-item')[:3]:
                try:
                    name_elem = item.select_one('.s-item__title')
                    price_elem = item.select_one('.s-item__price')
                    link_elem = item.select_one('a.s-item__link')
                    
                    if name_elem and price_elem and link_elem:
                        name = name_elem.get_text().strip()
                        price_text = price_elem.get_text().strip()
                        link = link_elem.get('href', '')
                        
                        price_num = float(re.sub(r'[^\d.]', '', price_text) or '0')
                        if price_num > 0:
                            results.append({
                                "name": name[:60],
                                "price": f"€{price_num:.2f}",
                                "price_num": price_num,
                                "link": link,
                                "source": "eBay",
                                "website": website,
                                "live": True
                            })
                except:
                    continue
        
        # Currys scraping
        elif website == "currys":
            for item in soup.select('div.productCardImg, li.productCard')[:3]:
                try:
                    name_elem = item.select_one('a.productCardImg__link, .productName')
                    price_elem = item.select_one('span.productPriceText, .productPrice')
                    
                    if name_elem and price_elem:
                        name = name_elem.get_text().strip()
                        price_text = price_elem.get_text().strip()
                        
                        price_num = float(re.sub(r'[^\d.]', '', price_text) or '0')
                        if price_num > 0:
                            results.append({
                                "name": name[:60],
                                "price": f"€{price_num:.2f}",
                                "price_num": price_num,
                                "link": "https://www.currys.ie/",
                                "source": "Currys",
                                "website": website,
                                "live": True
                            })
                except:
                    continue
        
        # Tesco scraping
        elif website == "tesco":
            try:
                for item in soup.select('li.product, div.product-item')[:3]:
                    try:
                        name_elem = item.select_one('span.productName, a.productLink, h3')
                        price_elem = item.select_one('span.value, .productPrice, span.price')
                        
                        if name_elem and price_elem:
                            name = name_elem.get_text().strip()
                            price_text = price_elem.get_text().strip()
                            
                            price_num = float(re.sub(r'[^\d.]', '', price_text) or '0')
                            if price_num > 0:
                                results.append({
                                    "name": name[:60],
                                    "price": f"€{price_num:.2f}",
                                    "price_num": price_num,
                                    "link": "https://www.tesco.ie/",
                                    "source": "Tesco",
                                    "website": website,
                                    "live": True
                                })
                    except:
                        continue
            except:
                pass
            
            # If live scraping fails, use realistic Tesco reference pricing
            if not results:
                product_lower = product_name.lower()
                print(f"🔎 Tesco reference lookup for: '{product_lower}'")
                
                # REALISTIC TESCO IRELAND REFERENCE PRICES
                tesco_prices = {
                    # Grocery prices
                    "milk whole 1l": 1.29, "milk whole 2l": 1.99,
                    "milk skimmed 1l": 0.99, "milk semi-skimmed 1l": 1.09,
                    "milk oat 1l": 2.49, "milk almond 1l": 2.29,
                    "bread white": 0.95, "bread brown": 1.15, "bread wholemeal": 1.25, "bread sourdough": 2.49,
                    "cheddar cheese 200g": 3.99, "mozzarella cheese": 2.49, "parmesan cheese": 4.99,
                    "coffee arabica 250g": 4.99, "coffee 500g": 7.99, "coffee 1kg": 15.99,
                    "cereal cornflakes": 2.99, "cereal cheerios": 3.49, "cereal muesli": 4.99,
                    "chocolate milk": 1.50, "chocolate dark": 2.99,
                    "butter 250g": 2.49, "butter 500g": 4.49,
                    "eggs 6": 1.99, "eggs 12": 3.49,
                    "yogurt": 1.50, "yogurt greek": 2.99,
                }
                
                # Find matching price
                price_num = None
                for key, price in tesco_prices.items():
                    if key in product_lower or product_lower in key:
                        print(f"✅ MATCHED: '{key}' -> €{price}")
                        price_num = price
                        break
                
                if not price_num:
                    print(f"❌ No match found for '{product_lower}' in Tesco prices")
                
                if price_num:
                    results.append({
                        "name": product_name,
                        "price": f"€{price_num:.2f}",
                        "price_num": price_num,
                        "link": "https://www.tesco.ie/",
                        "source": "Tesco",
                        "website": website,
                        "live": False,
                        "reference": "Tesco Ireland"
                    })
        
        # Dunnes Stores scraping
        elif website == "dunnes":
            try:
                for item in soup.select('div.product, li.productCard')[:3]:
                    try:
                        name_elem = item.select_one('span.productName, a.productLink')
                        price_elem = item.select_one('span.price, .productPrice')
                        
                        if name_elem and price_elem:
                            name = name_elem.get_text().strip()
                            price_text = price_elem.get_text().strip()
                            
                            price_num = float(re.sub(r'[^\d.]', '', price_text) or '0')
                            if price_num > 0:
                                results.append({
                                    "name": name[:60],
                                    "price": f"€{price_num:.2f}",
                                    "price_num": price_num,
                                    "link": "https://www.dunnesstores.com/",
                                    "source": "Dunnes",
                                    "website": website,
                                    "live": True
                                })
                    except:
                        continue
            except:
                pass
            
            if not results:
                product_lower = product_name.lower()
                dunnes_prices = {
                    "milk whole 1l": 1.35, "milk whole 2l": 2.05, "milk skimmed 1l": 1.05,
                    "bread white": 1.00, "bread brown": 1.20, "bread sourdough": 2.55,
                    "cheese 200g": 3.85, "coffee 250g": 5.15, "cereal": 3.05,
                    "chocolate": 1.55, "butter 250g": 2.55, "eggs 6": 2.05, "yogurt": 1.55,
                }
                
                price_num = None
                for key, price in dunnes_prices.items():
                    if key in product_lower or product_lower in key:
                        price_num = price
                        break
                
                if price_num:
                    results.append({
                        "name": product_name,
                        "price": f"€{price_num:.2f}",
                        "price_num": price_num,
                        "link": "https://www.dunnesstores.com/",
                        "source": "Dunnes",
                        "website": website,
                        "live": False,
                        "reference": "Dunnes"
                    })
        
        # SuperValu scraping
        elif website == "supervalu":
            if not results:
                product_lower = product_name.lower()
                supervalu_prices = {
                    "milk whole 1l": 1.32, "milk whole 2l": 2.02, "milk skimmed 1l": 1.02,
                    "bread white": 0.98, "bread brown": 1.18, "bread sourdough": 2.52,
                    "cheese 200g": 3.92, "coffee 250g": 5.09, "cereal": 3.02,
                    "chocolate": 1.52, "butter 250g": 2.52, "eggs 6": 2.02, "yogurt": 1.52,
                }
                
                price_num = None
                for key, price in supervalu_prices.items():
                    if key in product_lower or product_lower in key:
                        price_num = price
                        break
                
                if price_num:
                    results.append({
                        "name": product_name,
                        "price": f"€{price_num:.2f}",
                        "price_num": price_num,
                        "link": "https://www.supervalu.ie/",
                        "source": "SuperValu",
                        "website": website,
                        "live": False,
                        "reference": "SuperValu"
                    })
        
        # Lidl scraping
        elif website == "lidl":
            if not results:
                product_lower = product_name.lower()
                lidl_prices = {
                    "milk whole 1l": 1.09, "milk whole 2l": 1.79, "milk skimmed 1l": 0.89,
                    "bread white": 0.79, "bread brown": 0.99, "bread sourdough": 2.29,
                    "cheese 200g": 2.99, "coffee 250g": 3.99, "cereal": 2.29,
                    "chocolate": 1.19, "butter 250g": 1.99, "eggs 6": 1.59, "yogurt": 1.09,
                }
                
                price_num = None
                for key, price in lidl_prices.items():
                    if key in product_lower or product_lower in key:
                        price_num = price
                        break
                
                if price_num:
                    results.append({
                        "name": product_name,
                        "price": f"€{price_num:.2f}",
                        "price_num": price_num,
                        "link": "https://www.lidl.ie/",
                        "source": "Lidl",
                        "website": website,
                        "live": False,
                        "reference": "Lidl (Budget)"
                    })
        
        # Aldi scraping
        elif website == "aldi":
            if not results:
                product_lower = product_name.lower()
                aldi_prices = {
                    "milk whole 1l": 1.12, "milk whole 2l": 1.82, "milk skimmed 1l": 0.92,
                    "bread white": 0.82, "bread brown": 1.02, "bread sourdough": 2.32,
                    "cheese 200g": 3.09, "coffee 250g": 4.29, "cereal": 2.49,
                    "chocolate": 1.29, "butter 250g": 2.09, "eggs 6": 1.72, "yogurt": 1.19,
                }
                
                price_num = None
                for key, price in aldi_prices.items():
                    if key in product_lower or product_lower in key:
                        price_num = price
                        break
                
                if price_num:
                    results.append({
                        "name": product_name,
                        "price": f"€{price_num:.2f}",
                        "price_num": price_num,
                        "link": "https://www.aldi.ie/",
                        "source": "Aldi",
                        "website": website,
                        "live": False,
                        "reference": "Aldi (Budget)"
                    })
        
        # If no live data, use reference pricing for all other retailers
        if not results:
            product_lower = product_name.lower()
            
            # REALISTIC REFERENCE PRICES BY RETAILER & CATEGORY
            reference_prices = {
                "amazon": {
                    # Electronics
                    "iphone 15": 999, "iphone 15 pro": 1199, "iphone 15 max": 1299,
                    "galaxy s24": 899, "galaxy s24 ultra": 1299,
                    "macbook air m2": 1199, "macbook pro m3": 1999,
                    "ipad pro": 1099, "galaxy tab": 449,
                    "airpods": 279, "airpods pro": 349, "sony headphone": 199,
                    "canon camera": 699, "nikon dslr": 899,
                    "apple watch": 349, "galaxy watch": 299,
                    # Clothing
                    "nike shoe": 129, "adidas shoe": 99, "shoe": 89,
                    "t-shirt": 29, "shirt": 49,
                    "jeans": 79, "dress": 69, "jacket": 149,
                    # Home & Kitchen
                    "microwave": 149, "blender": 99, "coffee maker": 79,
                    "pillow": 49, "mattress": 599, "towel": 19,
                    # Books
                    "book paperback": 14.99, "book hardcover": 24.99,
                    # Sports
                    "bicycle": 399, "tennis racket": 149,
                },
                "ebay": {
                    # Electronics (usually cheaper on eBay)
                    "iphone 15": 949, "iphone 15 pro": 1149, "iphone 15 max": 1249,
                    "galaxy s24": 849, "galaxy s24 ultra": 1249,
                    "macbook air m2": 1149, "macbook pro m3": 1899,
                    "ipad pro": 1049, "galaxy tab": 399,
                    "airpods": 249, "airpods pro": 299, "sony headphone": 169,
                    "canon camera": 649, "nikon dslr": 799,
                    "apple watch": 299, "galaxy watch": 249,
                    # Clothing
                    "nike shoe": 109, "adidas shoe": 79, "shoe": 69,
                    "t-shirt": 19, "shirt": 39,
                    "jeans": 59, "dress": 49, "jacket": 119,
                    # Home & Kitchen
                    "microwave": 129, "blender": 79, "coffee maker": 59,
                    "pillow": 39, "mattress": 549, "towel": 14,
                    # Books
                    "book paperback": 9.99, "book hardcover": 14.99,
                    # Sports
                    "bicycle": 349, "tennis racket": 99,
                },
                "currys": {
                    # Electronics (competitive pricing)
                    "iphone 15": 979, "iphone 15 pro": 1179, "iphone 15 max": 1279,
                    "galaxy s24": 879, "galaxy s24 ultra": 1279,
                    "macbook air m2": 1179, "macbook pro m3": 1979,
                    "ipad pro": 1099, "galaxy tab": 429,
                    "airpods": 269, "airpods pro": 329, "sony headphone": 189,
                    "canon camera": 679, "nikon dslr": 849,
                    "apple watch": 329, "galaxy watch": 279,
                    # Home & Kitchen
                    "microwave": 139, "blender": 89, "coffee maker": 69,
                }
            }
            
            retailer_prices = reference_prices.get(website, {})
            
            # Find matching price
            price_num = None
            for key, price in retailer_prices.items():
                if key in product_lower or product_lower in key:
                    price_num = price
                    break
            
            if price_num:
                results.append({
                    "name": product_name,
                    "price": f"€{price_num:.2f}",
                    "price_num": price_num,
                    "link": RETAILER_URLS.get(website, ""),
                    "source": website.capitalize(),
                    "website": website,
                    "live": False,
                    "reference": "Reference pricing"
                })
        
        if results:
            print(f"✅ Found pricing for {website}")
            return results[:1]
        else:
            print(f"⚠️ No pricing found for {website}")
            return []
            
    except Exception as e:
        print(f"⚠️ Error fetching from {website}: {str(e)}")
        return []

@app.get("/")
async def home():
    """Serve home page"""
    try:
        html_path = os.path.join(APP_DIR, "templates", "index.html")
        with open(html_path, "r", encoding="utf-8") as f:
            return HTMLResponse(f.read())
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/cart-trigger")
async def cart_trigger():
    """Serve cart trigger page for extension communication"""
    try:
        html_path = os.path.join(APP_DIR, "templates", "cart_trigger.html")
        with open(html_path, "r", encoding="utf-8") as f:
            return HTMLResponse(f.read())
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/health")
async def health():
    """Health check endpoint"""
    return JSONResponse({
        "status": "ok",
        "rag_ready": rag_index.is_ready,
        "cache_items": len(PRICE_CACHE) if 'PRICE_CACHE' in globals() else 0
    })

def extract_variants_from_results(results: List[Dict]) -> Dict[str, List]:
    """Extract unique variants (sizes, types) from price results"""
    sizes = set()
    types = set()
    
    for result in results:
        matched_key = result.get("matched_key", "").lower()
        
        # Extract size (ml, l, g, kg)
        size_match = re.search(r'(\d+(?:\.\d+)?)\s*(ml|l\b|g\b|kg)', matched_key)
        if size_match:
            sizes.add(size_match.group(0))
        
        # Extract type keywords
        type_keywords = ['whole', 'skimmed', 'semi-skimmed', 'oat', 'almond', 'lactose-free', 
                'white', 'brown', 'sourdough', 'dark', 'greek', 'plain']
        for keyword in type_keywords:
            if keyword in matched_key:
                types.add(keyword)
    
    return {
        "sizes": sorted(list(sizes)),
        "types": sorted(list(types))
    }

def group_results_by_variant(results: List[Dict], variant_key: str = None) -> Dict[str, List]:
    """Group price results by variant (size/type)"""
    grouped = {}
    
    for result in results:
        matched_key = result.get("matched_key", "").lower()
        
        # Use matched_key as grouping key (e.g., "milk whole 1l")
        if variant_key:
            if variant_key not in matched_key:
                continue
        
        if matched_key not in grouped:
            grouped[matched_key] = []
        grouped[matched_key].append(result)
    
    # Sort each group by price
    for key in grouped:
        grouped[key].sort(key=lambda x: x["price_num"])
    
    return grouped

@app.post("/chat")
async def chat(request: Request):
    """Smart Price Comparison: Ask questions until we have ONE specific product"""
    data = await request.json()
    user_message = data.get("message", "").strip()
    context = data.get("context", {})
    
    if not user_message:
        return JSONResponse({"reply": "What product would you like to compare prices for?"})

    # Guided flow: product -> variety -> websites
    if context.get("awaiting_product_name"):
        product_name = user_message.strip()
        reply = f"""<div style="padding: 16px;">
    <div style="font-size: 15px; font-weight: bold; margin-bottom: 12px; color: #333;">
        Great. What variety do you want for <strong>{product_name}</strong>?
    </div>
    <div style="font-size: 13px; color: #888;">
        Example: oat 1L, whole milk 2L, anti-frizz 50ml, black XL. Type 'skip' if no variety.
    </div>
</div>"""
        return JSONResponse({
            "reply": reply,
            "context": {
                "awaiting_variety": True,
                "selected_product": product_name
            }
        })

    if context.get("awaiting_variety"):
        selected_product = context.get("selected_product", "").strip()
        variety = user_message.strip()
        if variety.lower() in ["skip", "na", "n/a", "none", "no"]:
            variety = ""

        reply = """<div style="padding: 16px;">
    <div style="font-size: 15px; font-weight: bold; margin-bottom: 12px; color: #333;">
        Which websites should I compare?
    </div>
    <div style="font-size: 13px; color: #888;">
        Enter comma-separated websites, or tap buttons to auto-fill: tesco, dunnes, supervalu, amazon, ebay, lidl, aldi, currys
    </div>
    <div style="margin-top: 10px;">
        <button class="variant-btn website-chip" onclick="pickWebsite('tesco', event)">Tesco</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('dunnes', event)">Dunnes</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('supervalu', event)">SuperValu</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('lidl', event)">Lidl</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('aldi', event)">Aldi</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('amazon', event)">Amazon</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('ebay', event)">eBay</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('currys', event)">Currys</button>
    </div>
    <div style="margin-top: 12px;">
        <button class="variant-btn website-apply-btn" onclick="submitWebsiteSelection()">Compare Selected Websites</button>
    </div>
    <div style="font-size: 12px; color: #999; margin-top: 8px;">
        You can also type manually: tesco,dunnes,amazon
    </div>
</div>"""
        return JSONResponse({
            "reply": reply,
            "context": {
                "awaiting_websites": True,
                "selected_product": selected_product,
                "selected_variety": variety
            }
        })

    if context.get("awaiting_websites"):
        selected_product = context.get("selected_product", "").strip()
        selected_variety = context.get("selected_variety", "").strip()
        websites = parse_requested_websites(user_message)

        if not websites:
            return JSONResponse({
                "reply": """<div style="padding: 16px;">
    <div style="font-size: 15px; font-weight: bold; margin-bottom: 12px; color: #333;">
        Please provide valid website names.
    </div>
    <div style="font-size: 13px; color: #888;">
        Select websites below, then click Compare Selected Websites.
    </div>
    <div style="margin-top: 10px;">
        <button class="variant-btn website-chip" onclick="pickWebsite('tesco', event)">Tesco</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('dunnes', event)">Dunnes</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('supervalu', event)">SuperValu</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('lidl', event)">Lidl</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('aldi', event)">Aldi</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('amazon', event)">Amazon</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('ebay', event)">eBay</button>
        <button class="variant-btn website-chip" onclick="pickWebsite('currys', event)">Currys</button>
    </div>
    <div style="margin-top: 12px;">
        <button class="variant-btn website-apply-btn" onclick="submitWebsiteSelection()">Compare Selected Websites</button>
    </div>
</div>""",
                "context": {
                    "awaiting_websites": True,
                    "selected_product": selected_product,
                    "selected_variety": selected_variety
                }
            })

        full_product = selected_product
        if selected_variety:
            full_product = f"{selected_product} {selected_variety}".strip()

        product_category = identify_product_category(full_product)
        specs = {
            "selected_websites": websites,
            "variety": selected_variety
        }
        return await perform_price_comparison(full_product, product_category, specs, full_product)

    # Optional first step: ask product explicitly on greeting/start messages
    if not context and user_message.lower() in ["hi", "hello", "hey", "start", "compare", "new"]:
        return JSONResponse({
            "reply": "What product do you want to compare?",
            "context": {
                "awaiting_product_name": True
            }
        })

    # Start guided flow from any fresh message (treated as product input)
    if not context:
        reply = f"""<div style="padding: 16px;">
    <div style="font-size: 15px; font-weight: bold; margin-bottom: 12px; color: #333;">
        Great. What variety do you want for <strong>{user_message}</strong>?
    </div>
    <div style="font-size: 13px; color: #888;">
        Example: oat 1L, whole milk 2L, anti-frizz 50ml, black XL. Type 'skip' if no variety.
    </div>
</div>"""
        return JSONResponse({
            "reply": reply,
            "context": {
                "awaiting_variety": True,
                "selected_product": user_message
            }
        })

    grocery_categories = ["milk", "bread", "cheese", "chocolate", "coffee", "cereal", "butter", "eggs", "yogurt"]

    # Handle generic spec-collection flow (e.g., dress -> size, color)
    if context.get("awaiting_product_spec"):
        original_product = context.get("original_product", "")
        product_category = context.get("product_category", identify_product_category(original_product))
        collected_specs = context.get("collected_specs", {})
        remaining_specs = context.get("remaining_specs", [])

        if not remaining_specs:
            return await perform_price_comparison(original_product, product_category, {}, original_product)

        current_spec = remaining_specs[0]
        chosen_value = user_message.strip()
        if chosen_value.lower() not in ["skip", "na", "n/a", "none", "no"]:
            collected_specs[current_spec] = chosen_value
        remaining_specs = remaining_specs[1:]

        if remaining_specs:
            next_spec = remaining_specs[0]
            spec_info = get_relevant_specs(product_category)
            next_question = spec_info.get("questions", {}).get(next_spec, f"Please specify {next_spec}.")
            reply = f"""<div style="padding: 16px;">
    <div style="font-size: 15px; font-weight: bold; margin-bottom: 12px; color: #333;">
        {next_question}
    </div>
    <div style="font-size: 13px; color: #888;">
        Type your choice
    </div>
</div>"""
            new_context = {
                "awaiting_product_spec": True,
                "original_product": original_product,
                "product_category": product_category,
                "collected_specs": collected_specs,
                "remaining_specs": remaining_specs
            }
            return JSONResponse({"reply": reply, "context": new_context})

        spec_info = get_relevant_specs(product_category)
        ordered_specs = spec_info.get("specs", [])
        appended_values = [collected_specs[s] for s in ordered_specs if s in collected_specs and collected_specs[s]]
        enhanced_product = " ".join([original_product] + appended_values)
        return await perform_price_comparison(enhanced_product, product_category, collected_specs, enhanced_product)
    
    # Handle follow-up responses
    if context.get("awaiting_size_choice"):
        original_product = context.get("original_product", "")
        chosen_size = user_message.lower().strip()
        
        # Now we have size, check if we need type
        enhanced_product = f"{original_product} {chosen_size}"
        product_category = identify_product_category(original_product)
        
        # Fetch with size to see if type variants exist
        try:
            temp_results = await get_live_prices(enhanced_product, product_category, {})
            variants = extract_variants_from_results(temp_results)
            
            # If multiple types exist, ask for type
            if len(variants["types"]) > 1:
                type_options = " or ".join([t.title() for t in variants["types"]])
                reply = f"""<div style="padding: 16px;">
    <div style="font-size: 15px; font-weight: bold; margin-bottom: 12px; color: #333;">
        What type of {original_product} do you want?
    </div>
    <div style="font-size: 14px; color: #666; margin-bottom: 16px;">
        Available: {type_options}
    </div>
    <div style="font-size: 13px; color: #888;">
        Type your choice (e.g., "whole" or "skimmed")
    </div>
</div>"""
                new_context = {
                    "awaiting_type_choice": True,
                    "original_product": original_product,
                    "chosen_size": chosen_size
                }
                return JSONResponse({"reply": reply, "context": new_context})
            
            # No type variants, show results
            return await perform_price_comparison(enhanced_product, product_category, {}, enhanced_product)
        except:
            return await perform_price_comparison(enhanced_product, product_category, {}, enhanced_product)
    
    if context.get("awaiting_type_choice"):
        original_product = context.get("original_product", "")
        chosen_size = context.get("chosen_size", "")
        chosen_type = user_message.lower().strip()
        
        # Build fully specified product
        enhanced_product = f"{chosen_type} {original_product} {chosen_size}"
        product_category = identify_product_category(original_product)
        
        return await perform_price_comparison(enhanced_product, product_category, {}, enhanced_product)
    
    # Initial request - check what's specified
    product_category = identify_product_category(user_message)
    product_params = extract_product_params(user_message)
    has_size = product_params["size"] is not None
    has_type = product_params["type"] is not None

    # For non-grocery categories (e.g., dress), ask required specs first
    if product_category not in grocery_categories:
        spec_info = get_relevant_specs(product_category)
        required_specs = spec_info.get("specs", [])
        collected_specs = {}

        if "size" in required_specs and product_params.get("size"):
            collected_specs["size"] = product_params["size"]
        if "color" in required_specs and product_params.get("color"):
            collected_specs["color"] = product_params["color"]
        if "type" in required_specs and product_params.get("type"):
            collected_specs["type"] = product_params["type"]
        if "brand" in required_specs and product_params.get("brand"):
            collected_specs["brand"] = product_params["brand"]

        remaining_specs = [s for s in required_specs if s not in collected_specs]
        if remaining_specs:
            next_spec = remaining_specs[0]
            question = spec_info.get("questions", {}).get(next_spec, f"Please specify {next_spec}.")
            reply = f"""<div style="padding: 16px;">
    <div style="font-size: 15px; font-weight: bold; margin-bottom: 12px; color: #333;">
        {question}
    </div>
    <div style="font-size: 13px; color: #888;">
        Type your choice
    </div>
</div>"""
            new_context = {
                "awaiting_product_spec": True,
                "original_product": user_message,
                "product_category": product_category,
                "collected_specs": collected_specs,
                "remaining_specs": remaining_specs
            }
            return JSONResponse({"reply": reply, "context": new_context})
    
    # Fetch to see what variants exist
    try:
        all_results = await get_live_prices(user_message, product_category, {})
        
        if len(all_results) == 0:
            return JSONResponse({"reply": f"Sorry, no results found for '{user_message}'."})
        
        variants = extract_variants_from_results(all_results)
        
        # Ask for missing specifications ONE AT A TIME
        # Priority: size first, then type
        if not has_size and len(variants["sizes"]) > 1:
            size_options = " or ".join(variants["sizes"])
            reply = f"""<div style="padding: 16px;">
    <div style="font-size: 15px; font-weight: bold; margin-bottom: 12px; color: #333;">
        What size of {user_message} do you want?
    </div>
    <div style="font-size: 14px; color: #666; margin-bottom: 16px;">
        Available: {size_options}
    </div>
    <div style="font-size: 13px; color: #888;">
        Type your choice (e.g., "1l" or "500ml")
    </div>
</div>"""
            new_context = {
                "awaiting_size_choice": True,
                "original_product": user_message
            }
            return JSONResponse({"reply": reply, "context": new_context})
        
        if not has_type and len(variants["types"]) > 1:
            type_options = " or ".join([t.title() for t in variants["types"]])
            reply = f"""<div style="padding: 16px;">
    <div style="font-size: 15px; font-weight: bold; margin-bottom: 12px; color: #333;">
        What type of {user_message} do you want?
    </div>
    <div style="font-size: 14px; color: #666; margin-bottom: 16px;">
        Available: {type_options}
    </div>
    <div style="font-size: 13px; color: #888;">
        Type your choice (e.g., "whole" or "skimmed")
    </div>
</div>"""
            new_context = {
                "awaiting_type_choice": True,
                "original_product": user_message,
                "chosen_size": product_params["size"] if has_size else ""
            }
            return JSONResponse({"reply": reply, "context": new_context})
        
        # All specifications provided or only one variant exists - show results
        return await perform_price_comparison(user_message, product_category, {}, user_message)
        
    except Exception as e:
        print(f"Error: {e}")
        return await perform_price_comparison(user_message, product_category, {}, user_message)


async def perform_price_comparison(product_name: str, product_category: str, specs: dict, full_product: str):
    """Perform LIVE price comparison using smart retailer selection"""
    print(f"💰 Comparing LIVE prices for: '{full_product}'")
    print(f"   Product: '{product_name}', Category: '{product_category}', Specs: {specs}")
    
    # Extract enhanced product parameters for better matching
    product_params = extract_product_params(full_product)
    enhanced_query = product_params["enhanced_query"]
    
    print(f"🎯 Original: '{full_product}'")
    print(f"🎯 Enhanced: '{enhanced_query}'")
    if product_params["size"]:
        print(f"   Size: {product_params['size']}")
    if product_params["type"]:
        print(f"   Type: {product_params['type']}")
    
    try:
        # Fetch LIVE prices using the enhanced query
        all_results = await get_live_prices(enhanced_query, product_category, specs)

        # Deduplicate by source (+variant if available): keep cheapest entry
        best_by_source = {}
        for result in all_results:
            key = f"{result.get('source', '').lower()}::{result.get('matched_key', '').lower()}"
            existing = best_by_source.get(key)
            if not existing or result.get("price_num", float('inf')) < existing.get("price_num", float('inf')):
                best_by_source[key] = result
        all_results = list(best_by_source.values())

        # If user selected specific websites, filter strictly to those retailers
        selected_websites = specs.get("selected_websites", []) if isinstance(specs, dict) else []
        if selected_websites:
            allowed = {normalize_retailer_name(w) for w in selected_websites}
            filtered = []
            for result in all_results:
                source_name = normalize_retailer_name(result.get("source", ""))
                if source_name in allowed:
                    filtered.append(result)
            all_results = filtered
        
        print(f"✓ Found {len(all_results)} LIVE price results")
    except Exception as e:
        print(f"Error fetching live prices: {e}")
        all_results = []
    
    # If no live data found
    if not all_results:
        selected_websites = specs.get("selected_websites", []) if isinstance(specs, dict) else []
        if selected_websites:
            website_text = ", ".join(selected_websites)

            quick_links = []
            for website in selected_websites:
                search_url = build_retailer_search_url(website, full_product)
                label = website.capitalize()
                quick_links.append(
                    f"<a href=\"{search_url}\" target=\"_blank\" style=\"display:inline-block;margin:6px 8px 0 0;padding:10px 14px;border-radius:8px;background:#EEF2FF;color:#3B5BDB;text-decoration:none;font-weight:600;\">🔎 Open {label}</a>"
                )

            links_html = "".join(quick_links)
            reply = (
                f"No exact price match found for '<strong>{full_product}</strong>' on: {website_text}.<br><br>"
                f"You can still continue shopping from these direct search links:<br>{links_html}<br><br>"
                f"Try another variety or website combo for exact price comparison."
            )
        else:
            reply = f"Sorry, no results found for '{full_product}'.\n\nTry a different product name or size/type."
        return JSONResponse({"reply": reply, "context": {}})
    
    # Sort by price
    all_results.sort(key=lambda x: x["price_num"])
    cheapest = all_results[0]
    
    # Show what we found
    found_variant = all_results[0].get("matched_key", full_product)
    
    # Prepare specs for JSON
    specs_json = json.dumps(specs).replace('"', "'")
    cheapest_retailer = cheapest['source'].lower().replace(" ", "")
    
    # Build HTML-formatted response - show ONLY the requested variant (top 10 max)
    reply = f"""<div style="width: 100%;">
    <div style="font-size: 16px; font-weight: bold; margin-bottom: 8px; color: #333;">
        🛒 Prices for: <strong style="color: #5C7CFA;">{found_variant}</strong>
    </div>
    <div style="font-size: 13px; color: #888; margin-bottom: 16px;">
        Found {len(all_results)} store(s)
    </div>
    
    <div style="background: linear-gradient(135deg, #5C7CFA 0%, #748FFC 100%); padding: 20px; border-radius: 12px; margin-bottom: 20px; color: white; box-shadow: 0 4px 15px rgba(92, 124, 250, 0.3);">
        <div style="font-size: 14px; font-weight: 600; margin-bottom: 10px;">✨ BEST DEAL</div>
        <div style="font-size: 24px; font-weight: bold; margin-bottom: 6px;">{cheapest['price']}</div>
        <div style="font-size: 13px; margin-bottom: 15px; opacity: 0.95;">at <strong>{cheapest['source']}</strong></div>
        <button class="quick-add-cheapest-btn" onclick="addToCart('{cheapest_retailer}', '{full_product}', {specs_json})" style="width: 100%; padding: 12px; background: white; color: #5C7CFA; border: none; border-radius: 8px; font-weight: 700; font-size: 15px; cursor: pointer; transition: all 0.3s ease;">
            🚀 Add Cheapest to Cart Now
        </button>
    </div>
    """
    
    # Show top 10 results only
    for i, result in enumerate(all_results[:10]):
        price_diff = result['price_num'] - cheapest['price_num']
        retailer = result['source'].lower().replace(" ", "")
        
        if i == 0:
            reply += f"""
    <div class="price-result cheapest">
        <div class="price-result-header">
            🥇 #{i+1} - {result['source'].upper()} <span class="price-result-cheapest">✓ CHEAPEST</span>
        </div>
        <div class="price-result-price">
            {result['price']}
        </div>
        <div class="price-result-link">
            <a href="{result['link']}" target="_blank">View Store →</a>
            <button class="add-to-cart-btn" onclick="addToCart('{retailer}', '{full_product}', {specs_json})">
                🛒 Add to Cart
            </button>
        </div>
    </div>
            """
        else:
            extra = f"<span class='price-result-diff'>(+€{price_diff:.2f} more)</span>" if price_diff > 0 else ""
            reply += f"""
    <div class="price-result">
        <div class="price-result-header">#{i+1} - {result['source']}</div>
        <div class="price-result-price">
            {result['price']} {extra}
        </div>
        <div class="price-result-link">
            <a href="{result['link']}" target="_blank">View Store →</a>
            <button class="add-to-cart-btn" onclick="addToCart('{retailer}', '{full_product}', {specs_json})">
                🛒 Add to Cart
            </button>
        </div>
    </div>
            """
    
    if len(all_results) > 1:
        save_amount = all_results[-1]['price_num'] - cheapest['price_num']
        reply += f"""
    <div style="background: #FFF9E6; border-left: 4px solid #F39C12; padding: 12px; margin-top: 15px; border-radius: 6px; color: #856404;">
        💡 Save <strong>€{save_amount:.2f}</strong> by shopping at {cheapest['source']}!
    </div>
    """
    
    reply += "</div>"
    
    return JSONResponse({"reply": reply, "context": {}})


# ==================== ADMIN ENDPOINTS ====================

def validate_product_schema(product: dict) -> tuple:
    """Validate a product object against the required schema."""
    required_fields = ["id", "name", "brand", "category"]
    for field in required_fields:
        if field not in product:
            return False, f"Missing required field: {field}"
    
    if not isinstance(product.get("id"), (str, int)):
        return False, "Field 'id' must be string or integer"
    if not isinstance(product.get("name"), str):
        return False, "Field 'name' must be string"
    if not isinstance(product.get("brand"), str):
        return False, "Field 'brand' must be string"
    if not isinstance(product.get("category"), str):
        return False, "Field 'category' must be string"
    
    if "attributes" in product and not isinstance(product["attributes"], dict):
        return False, "Field 'attributes' must be a dictionary"
    if "keywords" in product and not isinstance(product["keywords"], list):
        return False, "Field 'keywords' must be a list"
    if "retailers" in product and not isinstance(product["retailers"], list):
        return False, "Field 'retailers' must be a list"
    
    return True, "Valid"


@app.post("/admin/upload-catalog")
async def upload_catalog(file: UploadFile = File(...)):
    """Upload JSON file to update product catalog"""
    try:
        contents = await file.read()
        products = json.loads(contents)
        
        if not isinstance(products, list):
            return JSONResponse({"status": "error", "message": "JSON must be an array of products", "total_products": 0}, status_code=400)
        
        valid_products = []
        errors = []
        for idx, product in enumerate(products):
            is_valid, msg = validate_product_schema(product)
            if not is_valid:
                errors.append(f"Product {idx}: {msg}")
            else:
                valid_products.append(product)
        
        if not valid_products:
            return JSONResponse({"status": "error", "message": f"No valid products found", "total_products": 0}, status_code=400)
        
        data_path = os.path.join(os.path.dirname(__file__), "data", "products.json")
        existing_products = []
        if os.path.exists(data_path):
            with open(data_path, "r", encoding="utf-8") as f:
                existing_products = json.load(f)
        
        existing_ids = {p["id"] for p in existing_products}
        updated_count = 0
        added_count = 0
        
        for product in valid_products:
            if product["id"] in existing_ids:
                for i, existing in enumerate(existing_products):
                    if existing["id"] == product["id"]:
                        existing_products[i] = product
                        updated_count += 1
                        break
            else:
                existing_products.append(product)
                added_count += 1
        
        backup_path = data_path + f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        if os.path.exists(data_path):
            shutil.copy2(data_path, backup_path)
        
        os.makedirs(os.path.dirname(data_path), exist_ok=True)
        with open(data_path, "w", encoding="utf-8") as f:
            json.dump(existing_products, f, indent=2, ensure_ascii=False)
        
        global rag_index
        rag_index = RagIndex(data_path)
        
        return JSONResponse({
            "status": "success",
            "message": f"Added: {added_count}, Updated: {updated_count}",
            "added": added_count,
            "updated": updated_count,
            "total_products": len(existing_products),
            "rag_ready": rag_index.is_ready
        })
    
    except json.JSONDecodeError as e:
        return JSONResponse({"status": "error", "message": f"Invalid JSON: {str(e)}"}, status_code=400)
    except Exception as e:
        return JSONResponse({"status": "error", "message": f"Server error: {str(e)}"}, status_code=500)


@app.get("/admin/catalog/stats")
async def get_catalog_stats():
    """Get catalog statistics"""
    try:
        data_path = os.path.join(os.path.dirname(__file__), "data", "products.json")
        
        if not os.path.exists(data_path):
            return JSONResponse({"status": "success", "total_products": 0, "categories": [], "brands": [], "retailers": [], "rag_ready": False})
        
        with open(data_path, "r", encoding="utf-8") as f:
            products = json.load(f)
        
        categories = sorted(set(p.get("category", "uncategorized") for p in products))
        brands = sorted(set(p.get("brand", "unknown") for p in products))
        retailers = sorted(set(r for p in products for r in p.get("retailers", [])))
        
        return JSONResponse({
            "status": "success",
            "total_products": len(products),
            "categories": categories,
            "brands": brands,
            "retailers": retailers,
            "rag_ready": rag_index.is_ready,
            "file_path": data_path,
            "file_size_kb": os.path.getsize(data_path) / 1024 if os.path.exists(data_path) else 0
        })
    
    except Exception as e:
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)


@app.post("/admin/rebuild-index")
async def rebuild_index():
    """Rebuild RAG index"""
    try:
        global rag_index
        data_path = os.path.join(os.path.dirname(__file__), "data", "products.json")
        
        if not os.path.exists(data_path):
            return JSONResponse({"status": "error", "message": "No products.json file found"}, status_code=404)
        
        rag_index = RagIndex(data_path)
        
        if not rag_index.is_ready:
            return JSONResponse({"status": "error", "message": "Failed to rebuild index"}, status_code=400)
        
        return JSONResponse({"status": "success", "message": "RAG index rebuilt successfully", "rag_ready": rag_index.is_ready})
    
    except Exception as e:
        return JSONResponse({"status": "error", "message": f"Error rebuilding index: {str(e)}"}, status_code=500)


@app.get("/admin/cache/status")
async def get_cache_status_endpoint():
    """Get live price cache status and statistics"""
    try:
        cache_info = get_cache_status()
        return JSONResponse({
            "status": "success",
            "cache": cache_info,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)


@app.post("/admin/test-live-prices")
async def test_live_prices(request: Request):
    """Test live price fetching"""
    try:
        data = await request.json()
        product_name = data.get("product_name", "")
        product_category = data.get("category", "")
        specs = data.get("specs", {})
        
        if not product_name:
            return JSONResponse({"status": "error", "message": "product_name is required"}, status_code=400)
        
        print(f"🧪 Testing live prices for: {product_name} (category: {product_category})")
        
        # Test fetch
        results = await get_live_prices(product_name, product_category, specs)
        
        if not results:
            return JSONResponse({
                "status": "no_results",
                "message": f"No live prices found for '{product_name}'",
                "product_name": product_name,
                "category": product_category
            })
        
        return JSONResponse({
            "status": "success",
            "found": len(results),
            "results": results,
            "timestamp": datetime.now().isoformat()
        })
    
    except Exception as e:
        return JSONResponse({
            "status": "error",
            "message": str(e)
        }, status_code=500)


@app.post("/add-to-cart")
async def add_to_cart(request: Request):
    """Automated add-to-cart for a specific retailer."""
    try:
        data = await request.json()
        retailer = data.get("retailer", "").strip()
        product_name = data.get("product_name", "").strip()
        specs = data.get("specs", {})
        price = data.get("price", "")
        
        if not retailer or not product_name:
            return JSONResponse({
                "status": "error",
                "message": "retailer and product_name are required"
            }, status_code=400)
        
        print(f"🛒 Adding to cart: {product_name} at {retailer}")
        
        # Call cart automation (runs in background, browser opens on user's machine)
        result = CartAutomation.add_to_cart(retailer, product_name, specs)
        
        # Add URL to result for extension
        if result.get("status") == "success" and "url" in result:
            result["price"] = price
            result["product_name"] = product_name
        
        return JSONResponse(result)
        
    except Exception as e:
        print(f"❌ Cart automation error: {str(e)}")
        return JSONResponse({
            "status": "error",
            "message": str(e)
        }, status_code=500)
