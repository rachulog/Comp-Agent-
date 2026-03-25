// Generic content script for SuperValu, Lidl, Aldi, Amazon, eBay, Currys
// This script attempts to find and click add to cart buttons using common patterns

const RETAILER_CONFIGS = {
  'supervalu': {
    name: 'SuperValu',
    selectors: ['button.add-to-cart', 'button[aria-label*="Add"]', '.btn-add']
  },
  'lidl': {
    name: 'Lidl',
    selectors: ['button.add-to-cart', '.button--add-to-basket', 'button[data-testid="add-to-cart"]']
  },
  'aldi': {
    name: 'Aldi',
    selectors: ['button.add-to-cart', '.btn-add-to-cart', 'button[aria-label*="Add"]']
  },
  'amazon': {
    name: 'Amazon',
    selectors: ['#add-to-cart-button', 'input[name="submit.add-to-cart"]', '.a-button-input[aria-labelledby="submit.add-to-cart-announce"]']
  },
  'ebay': {
    name: 'eBay',
    selectors: ['a.ux-call-to-action', 'button[data-test-id="add-to-cart"]', '.btn-prim']
  },
  'currys': {
    name: 'Currys',
    selectors: ['button[data-component="AddToCartButton"]', '.add-to-cart', 'button[aria-label*="Add"]']
  }
};

// Detect which retailer this is
const hostname = window.location.hostname;
let currentRetailer = null;

if (hostname.includes('supervalu')) currentRetailer = 'supervalu';
else if (hostname.includes('lidl')) currentRetailer = 'lidl';
else if (hostname.includes('aldi')) currentRetailer = 'aldi';
else if (hostname.includes('amazon')) currentRetailer = 'amazon';
else if (hostname.includes('ebay')) currentRetailer = 'ebay';
else if (hostname.includes('currys')) currentRetailer = 'currys';

console.log(`Generic cart automation loaded for: ${currentRetailer}`);

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'FIND_AND_ADD_TO_CART') {
    console.log('Attempting to add product to cart:', message.productName);
    
    findAndAddToCart(message.productName, message.price, message.specs)
      .then(result => {
        sendResponse({ success: true, message: result });
        chrome.runtime.sendMessage({
          action: 'CART_ADDED_SUCCESS',
          data: { retailer: RETAILER_CONFIGS[currentRetailer]?.name || 'Unknown', product: message.productName }
        });
      })
      .catch(error => {
        sendResponse({ success: false, error: error.message });
        chrome.runtime.sendMessage({
          action: 'CART_ADDED_FAILURE',
          data: { retailer: RETAILER_CONFIGS[currentRetailer]?.name || 'Unknown', product: message.productName, error: error.message }
        });
      });
    
    return true;
  }
});

async function findAndAddToCart(productName, targetPrice, specs) {
  await sleep(2000); // Wait for page load
  
  const config = RETAILER_CONFIGS[currentRetailer];
  if (!config) {
    throw new Error('Unknown retailer');
  }
  
  // Try each selector
  for (const selector of config.selectors) {
    const buttons = document.querySelectorAll(selector);
    if (buttons.length > 0) {
      const button = buttons[0];
      button.scrollIntoView({ behavior: 'smooth', block: 'center' });
      await sleep(500);
      button.click();
      await sleep(1000);
      return `✅ Added "${productName}" to ${config.name} cart!`;
    }
  }
  
  // Fallback: try to find any button with "add" text
  const allButtons = document.querySelectorAll('button, a.btn, input[type="submit"]');
  for (const btn of allButtons) {
    const text = btn.textContent.toLowerCase();
    if (text.includes('add to cart') || text.includes('add to basket') || text.includes('add to trolley')) {
      btn.scrollIntoView({ behavior: 'smooth', block: 'center' });
      await sleep(500);
      btn.click();
      await sleep(1000);
      return `✅ Added "${productName}" to ${config.name} cart!`;
    }
  }
  
  throw new Error(`Could not find Add to Cart button on ${config.name} page`);
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}
