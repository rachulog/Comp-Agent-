"""
Cart assistant module - opens product pages for easy manual add-to-cart.
This approach is more reliable than browser automation and respects user privacy.
No login credentials needed - user can manually add to cart when page opens.
"""

import logging
import webbrowser
from urllib.parse import quote

logger = logging.getLogger(__name__)


class CartAssistant:
    """Opens retailer product pages for easy add-to-cart."""
    
    @staticmethod
    def open_product_amazon(product_name: str, specs: dict):
        """Open Amazon search for product."""
        try:
            search_url = f"https://www.amazon.co.uk/s?k={quote(product_name)}"
            webbrowser.open(search_url)
            logger.info(f"Amazon: Opened search for {product_name}")
            return {
                "status": "success",
                "retailer": "Amazon",
                "message": f"✅ Opening Amazon search for '{product_name}' in your browser.\n\n📝 Next: Click the product you want → Click 'Add to Basket' → Done!",
                "url": search_url
            }
        except Exception as e:
            logger.error(f"Amazon link failed: {str(e)}")
            return {
                "status": "error",
                "retailer": "Amazon",
                "message": f"Could not open Amazon: {str(e)}"
            }
    
    @staticmethod
    def open_product_ebay(product_name: str, specs: dict):
        """Open eBay search for product."""
        try:
            search_url = f"https://www.ebay.com/sch/i.html?_nkw={quote(product_name)}"
            webbrowser.open(search_url)
            logger.info(f"eBay: Opened search for {product_name}")
            return {
                "status": "success",
                "retailer": "eBay",
                "message": f"✅ Opening eBay search for '{product_name}' in your browser.\n\n📝 Next: Click the product → Click 'Add to cart' → Done!",
                "url": search_url
            }
        except Exception as e:
            logger.error(f"eBay link failed: {str(e)}")
            return {
                "status": "error",
                "retailer": "eBay",
                "message": f"Could not open eBay: {str(e)}"
            }
    
    @staticmethod
    def open_product_tesco(product_name: str, specs: dict):
        """Open Tesco search for product."""
        try:
            search_url = f"https://www.tesco.com/groceries/en-IE/search?query={quote(product_name)}"
            webbrowser.open(search_url)
            logger.info(f"Tesco: Opened search for {product_name}")
            return {
                "status": "success",
                "retailer": "Tesco",
                "message": f"✅ Opening Tesco search for '{product_name}' in your browser.\n\n📝 Next: Find your product → Click '+ Add' button → Done!",
                "url": search_url
            }
        except Exception as e:
            logger.error(f"Tesco link failed: {str(e)}")
            return {
                "status": "error",
                "retailer": "Tesco",
                "message": f"Could not open Tesco: {str(e)}"
            }
    
    @staticmethod
    def open_product_dunnes(product_name: str, specs: dict):
        """Open Dunnes Stores search for product."""
        try:
            search_url = f"https://www.dunnesstores.com/search?query={quote(product_name)}"
            webbrowser.open(search_url)
            logger.info(f"Dunnes: Opened search for {product_name}")
            return {
                "status": "success",
                "retailer": "Dunnes",
                "message": f"✅ Opening Dunnes Stores search for '{product_name}' in your browser.\n\n📝 Next: Click your product → Click 'Add to Basket' → Done!",
                "url": search_url
            }
        except Exception as e:
            logger.error(f"Dunnes link failed: {str(e)}")
            return {
                "status": "error",
                "retailer": "Dunnes",
                "message": f"Could not open Dunnes: {str(e)}"
            }
    
    @staticmethod
    def open_product_supervalu(product_name: str, specs: dict):
        """Open SuperValu search for product."""
        try:
            search_url = f"https://shop.supervalu.ie/shopping/search?query={quote(product_name)}"
            webbrowser.open(search_url)
            logger.info(f"SuperValu: Opened search for {product_name}")
            return {
                "status": "success",
                "retailer": "SuperValu",
                "message": f"✅ Opening SuperValu shopping search for '{product_name}' in your browser.\n\n📝 Next: Select product → Click 'Add to Basket' → Done!\n\nℹ️ If SuperValu shows 'Forbidden', it is a site/region/session restriction. In that case use Tesco/Dunnes for direct online checkout.",
                "url": search_url
            }
        except Exception as e:
            logger.error(f"SuperValu link failed: {str(e)}")
            return {
                "status": "error",
                "retailer": "SuperValu",
                "message": f"Could not open SuperValu: {str(e)}"
            }
    
    @staticmethod
    def open_product_lidl(product_name: str, specs: dict):
        """Open Lidl search for product."""
        try:
            search_url = f"https://www.lidl.ie/en/search?q={quote(product_name)}"
            webbrowser.open(search_url)
            logger.info(f"Lidl: Opened search for {product_name}")
            return {
                "status": "success",
                "retailer": "Lidl",
                "message": f"✅ Opening Lidl search for '{product_name}' in your browser.\n\n📝 Next: Find product → Click 'Add to basket' → Done!",
                "url": search_url
            }
        except Exception as e:
            logger.error(f"Lidl link failed: {str(e)}")
            return {
                "status": "error",
                "retailer": "Lidl",
                "message": f"Could not open Lidl: {str(e)}"
            }
    
    @staticmethod
    def open_product_aldi(product_name: str, specs: dict):
        """Open Aldi search for product."""
        try:
            search_url = f"https://www.aldi.ie/en/search?q={quote(product_name)}"
            webbrowser.open(search_url)
            logger.info(f"Aldi: Opened search for {product_name}")
            return {
                "status": "success",
                "retailer": "Aldi",
                "message": f"✅ Opening Aldi search for '{product_name}' in your browser.\n\n📝 Next: Click the product → Click 'Add to Basket' → Done!",
                "url": search_url
            }
        except Exception as e:
            logger.error(f"Aldi link failed: {str(e)}")
            return {
                "status": "error",
                "retailer": "Aldi",
                "message": f"Could not open Aldi: {str(e)}"
            }
    
    @staticmethod
    def add_to_cart(retailer: str, product_name: str, specs: dict = None):
        """
        Main entry point for opening product page.
        Opens the retailer's product search page in browser.
        
        Args:
            retailer: Retailer name (amazon, ebay, tesco, dunnes, supervalu, lidl, aldi)
            product_name: Product name to search
            specs: Dictionary of product specs (brand, size, etc.)
        
        Returns:
            Dictionary with status and message
        """
        if specs is None:
            specs = {}
        
        retailer_lower = retailer.lower().strip()
        
        if retailer_lower == "amazon":
            return CartAssistant.open_product_amazon(product_name, specs)
        elif retailer_lower == "ebay":
            return CartAssistant.open_product_ebay(product_name, specs)
        elif retailer_lower == "tesco":
            return CartAssistant.open_product_tesco(product_name, specs)
        elif retailer_lower == "dunnes":
            return CartAssistant.open_product_dunnes(product_name, specs)
        elif retailer_lower == "supervalu":
            return CartAssistant.open_product_supervalu(product_name, specs)
        elif retailer_lower == "lidl":
            return CartAssistant.open_product_lidl(product_name, specs)
        elif retailer_lower == "aldi":
            return CartAssistant.open_product_aldi(product_name, specs)
        else:
            return {
                "status": "error",
                "retailer": retailer,
                "message": f"Retailer '{retailer}' not supported"
            }


# Keep the old CartAutomation name for backward compatibility
CartAutomation = CartAssistant
