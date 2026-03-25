// Content script for Dunnes Stores cart automation
console.log('Dunnes Stores cart automation content script loaded');

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'FIND_AND_ADD_TO_CART') {
    console.log('Attempting to add product to cart:', message.productName);
    
    findAndAddToCart(message.productName, message.price, message.specs)
      .then(result => {
        sendResponse({ success: true, message: result });
        chrome.runtime.sendMessage({
          action: 'CART_ADDED_SUCCESS',
          data: { retailer: 'Dunnes', product: message.productName }
        });
      })
      .catch(error => {
        sendResponse({ success: false, error: error.message });
        chrome.runtime.sendMessage({
          action: 'CART_ADDED_FAILURE',
          data: { retailer: 'Dunnes', product: message.productName, error: error.message }
        });
      });
    
    return true;
  }
});

async function findAndAddToCart(productName, targetPrice, specs) {
  await sleep(2000); // Wait for page load
  
  // Look for common add to cart button selectors
  const selectors = [
    'button.add-to-cart',
    'button.add-to-basket',
    'button[aria-label*="Add to"]',
    '.btn-add-to-cart',
    'button[data-testid="add-to-cart"]',
    'button:has-text("Add to Cart")',
    'button:has-text("Add to Basket")'
  ];
  
  for (const selector of selectors) {
    const buttons = document.querySelectorAll(selector);
    if (buttons.length > 0) {
      buttons[0].scrollIntoView({ behavior: 'smooth', block: 'center' });
      await sleep(500);
      buttons[0].click();
      await sleep(1000);
      return `✅ Added "${productName}" to Dunnes Stores cart!`;
    }
  }
  
  throw new Error('Could not find Add to Cart button');
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}
