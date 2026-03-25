// Content script for Tesco cart automation
console.log('Tesco cart automation content script loaded');

// Listen for messages from background script
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'CHECK_LOGIN_STATE') {
    const signedIn = !isTescoLoginRequired();
    sendResponse({ success: true, signedIn });
    return true;
  }

  if (message.action === 'FIND_AND_ADD_TO_CART') {
    console.log('Attempting to add product to cart:', message.productName);
    
    findAndAddToCart(message.productName, message.price, message.specs)
      .then(result => {
        sendResponse({ success: true, message: result });
        chrome.runtime.sendMessage({
          action: 'CART_ADDED_SUCCESS',
          data: { retailer: 'Tesco', product: message.productName }
        });
      })
      .catch(error => {
        const loginRequired = String(error.message || '').includes('LOGIN_REQUIRED');
        sendResponse({
          success: false,
          error: error.message,
          errorCode: loginRequired ? 'LOGIN_REQUIRED' : undefined
        });
        chrome.runtime.sendMessage({
          action: 'CART_ADDED_FAILURE',
          data: { retailer: 'Tesco', product: message.productName, error: error.message }
        });
      });
    
    return true; // Keep channel open for async response
  }
});

// Find and click add to cart button
async function findAndAddToCart(productName, targetPrice, specs) {
  await waitForPageLoad();

  if (isTescoLoginRequired()) {
    throw new Error('LOGIN_REQUIRED: Tesco sign-in is required before adding items to basket.');
  }

  await sleep(1200);
  await smoothScrollToLoad();

  const normalizedQuery = normalizeText(productName);
  const queryWords = normalizedQuery.split(' ').filter(Boolean);

  const productCards = Array.from(document.querySelectorAll('[data-auto="product-tile"], .product-tile, li[class*="product"], article[class*="product"], [class*="product-details"]'));
  console.log(`Found ${productCards.length} candidate Tesco cards`);

  const scoredCards = productCards
    .map((card) => {
      const cardText = normalizeText(card.innerText || '');
      const score = similarityScore(cardText, queryWords);
      return { card, score, cardText };
    })
    .sort((a, b) => b.score - a.score);

  for (const entry of scoredCards.slice(0, 8)) {
    const addButton = findAddButtonInContainer(entry.card);
    if (!addButton) continue;

    await clickButton(addButton);
    await sleep(1200);

    if (basketLooksUpdated() || addedToastVisible()) {
      return `✅ Successfully added "${productName}" to Tesco cart`;
    }

    if (entry.score >= 2) {
      return `✅ Clicked add for best Tesco match: "${productName}"`;
    }
  }

  const globalButtons = findGlobalAddButtons();
  for (const button of globalButtons.slice(0, 5)) {
    await clickButton(button);
    await sleep(1000);
    if (basketLooksUpdated() || addedToastVisible()) {
      return `✅ Added product to Tesco cart`;
    }
  }

  throw new Error('Could not find a clickable Tesco add-to-cart button');
}

function isTescoLoginRequired() {
  const signInSelectors = [
    'a[href*="/account/login"]',
    'a[href*="/login"]',
    'button[aria-label*="Sign in"]',
    'a[aria-label*="Sign in"]',
    '[data-auto*="sign-in"]'
  ];

  for (const selector of signInSelectors) {
    const element = document.querySelector(selector);
    if (element && isVisible(element)) return true;
  }

  const bodyText = (document.body && document.body.innerText ? document.body.innerText : '').toLowerCase();
  if (bodyText.includes('sign in') && bodyText.includes('register')) {
    return true;
  }

  return false;
}

function isVisible(element) {
  const style = window.getComputedStyle(element);
  if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') {
    return false;
  }
  const rect = element.getBoundingClientRect();
  return rect.width > 0 && rect.height > 0;
}

// Helper: wait for page to load
function waitForPageLoad() {
  return new Promise(resolve => {
    if (document.readyState === 'complete') {
      resolve();
    } else {
      window.addEventListener('load', resolve);
    }
  });
}

// Helper: wait for element to appear
function waitForElement(selector, timeout = 5000) {
  return new Promise((resolve) => {
    const element = document.querySelector(selector);
    if (element) {
      resolve(element);
      return;
    }
    
    const observer = new MutationObserver(() => {
      const el = document.querySelector(selector);
      if (el) {
        observer.disconnect();
        resolve(el);
      }
    });
    
    observer.observe(document.body, {
      childList: true,
      subtree: true
    });
    
    setTimeout(() => {
      observer.disconnect();
      resolve(null);
    }, timeout);
  });
}

// Helper: sleep
function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

function normalizeText(value) {
  return (value || '')
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function similarityScore(cardText, queryWords) {
  let score = 0;
  for (const word of queryWords) {
    if (word.length < 2) continue;
    if (cardText.includes(word)) score += 1;
  }
  return score;
}

function findAddButtonInContainer(container) {
  const selectors = [
    'button[data-auto="add-button"]',
    'button[data-auto*="add"]',
    'button[aria-label*="Add"]',
    'button[aria-label*="add"]',
    'button[title*="Add"]',
    'button[class*="add"]',
    'button[class*="Add"]'
  ];

  for (const selector of selectors) {
    const button = container.querySelector(selector);
    if (isClickable(button)) return button;
  }
  return null;
}

function findGlobalAddButtons() {
  const candidates = Array.from(document.querySelectorAll('button[data-auto*="add"], button[aria-label*="Add"], button[class*="add"], button[class*="Add"]'));
  return candidates.filter((button) => isClickable(button));
}

function isClickable(button) {
  if (!button) return false;
  if (button.disabled) return false;
  const rect = button.getBoundingClientRect();
  if (rect.width < 8 || rect.height < 8) return false;
  if (rect.bottom < 0 || rect.top > window.innerHeight + 200) return false;
  return true;
}

async function clickButton(button) {
  button.scrollIntoView({ behavior: 'smooth', block: 'center' });
  await sleep(450);
  button.dispatchEvent(new MouseEvent('mouseover', { bubbles: true }));
  button.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
  button.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
  button.click();
}

function basketLooksUpdated() {
  const basketPanel = document.querySelector('[aria-label*="Basket"], [class*="basket"], [data-auto*="basket"]');
  if (!basketPanel) return false;
  const text = (basketPanel.textContent || '').toLowerCase();
  return !text.includes('£0.00') || /\b[1-9]\b/.test(text);
}

function addedToastVisible() {
  return !!document.querySelector('[class*="notification"], [data-auto*="notification"], [aria-live="polite"]');
}

async function smoothScrollToLoad() {
  window.scrollTo({ top: 300, behavior: 'smooth' });
  await sleep(350);
  window.scrollTo({ top: 0, behavior: 'smooth' });
  await sleep(350);
}
