// Background service worker for cart automation
let pendingCartRequests = [];
let resumeInProgress = false;

const PENDING_KEY = 'pendingCartRequest';

initPendingResumeWatcher();

// Listen for messages from popup or content scripts
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  console.log('Background received message:', message);
  
  if (message.action === 'ADD_TO_CART') {
    handleAddToCart(message.data)
      .then(result => sendResponse({ success: true, result }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true; // Keep channel open for async response
  }
  
  if (message.action === 'CART_ADDED_SUCCESS') {
    console.log('Cart addition successful:', message.data);
    // Notify popup if open
    chrome.runtime.sendMessage({ action: 'STATUS_UPDATE', status: 'success', data: message.data });
  }
  
  if (message.action === 'CART_ADDED_FAILURE') {
    console.error('Cart addition failed:', message.data);
    chrome.runtime.sendMessage({ action: 'STATUS_UPDATE', status: 'failure', data: message.data });
  }
});

// Handle add to cart request
async function handleAddToCart(data) {
  const { retailer, productName, price, url, specs } = data;
  
  console.log(`Adding to cart: ${productName} at ${retailer} - ${price}`);
  
  // Determine the target URL based on retailer
  const targetUrl = url || getRetailerSearchUrl(retailer, productName);
  
  // Check if tab with this retailer is already open
  const tabs = await chrome.tabs.query({ url: getRetailerPattern(retailer) });
  
  let targetTab;
  if (tabs.length > 0) {
    // Use existing tab
    targetTab = tabs[0];
    await chrome.tabs.update(targetTab.id, { active: true, url: targetUrl });
  } else {
    // Create new tab
    targetTab = await chrome.tabs.create({ url: targetUrl, active: true });
  }

  await waitForTabComplete(targetTab.id, 30000);
  await sleep(1000);

  try {
    const result = await executeRetailerAddFlow(targetTab.id, {
      retailer,
      productName,
      price,
      specs,
      url: targetUrl
    });
    await clearPendingRequest();
    return result;
  } catch (error) {
    const loginRequired = String(error.message || '').includes('LOGIN_REQUIRED');
    if (!loginRequired) {
      throw error;
    }

    const pending = {
      retailer,
      productName,
      price,
      specs,
      url: targetUrl,
      createdAt: Date.now()
    };

    await savePendingRequest(pending);
    await openTescoLogin(targetTab.id);

    return {
      success: true,
      message: `🔐 Login required for ${retailer}. Please sign in; I will auto-resume adding "${productName}" after login.`
    };
  }
}

async function executeRetailerAddFlow(tabId, data) {
  const retailer = String(data.retailer || '').toLowerCase();

  if (retailer === 'amazon') {
    const productUrl = await findAmazonProductUrl(tabId, data);
    if (productUrl && productUrl !== 'NO_MATCH') {
      await chrome.tabs.update(tabId, { url: productUrl, active: true });
      await waitForTabComplete(tabId, 30000);
      await sleep(1200);
      return sendToContentWithRetries(
        tabId,
        {
          action: 'ADD_CURRENT_PRODUCT_TO_CART',
          productName: data.productName,
          price: data.price,
          specs: data.specs
        },
        10,
        700
      );
    }
  }

  return sendToContentWithRetries(
    tabId,
    {
      action: 'FIND_AND_ADD_TO_CART',
      productName: data.productName,
      price: data.price,
      specs: data.specs
    },
    10,
    700
  );
}

async function findAmazonProductUrl(tabId, data) {
  try {
    const response = await sendToContentWithRetries(
      tabId,
      {
        action: 'FIND_PRODUCT_LINK',
        productName: data.productName,
        price: data.price,
        specs: data.specs
      },
      8,
      600
    );

    return response?.productUrl || null;
  } catch (error) {
    console.warn('Amazon product lookup failed, falling back to current page flow:', error);
    return null;
  }
}

function waitForTabComplete(tabId, timeoutMs = 30000) {
  return new Promise((resolve, reject) => {
    let settled = false;

    const cleanup = () => {
      settled = true;
      clearTimeout(timeout);
      chrome.tabs.onUpdated.removeListener(listener);
    };

    const listener = (updatedTabId, info) => {
      if (updatedTabId === tabId && info.status === 'complete' && !settled) {
        cleanup();
        resolve();
      }
    };

    const timeout = setTimeout(() => {
      if (settled) return;
      cleanup();
      reject(new Error('Timeout waiting for page to load'));
    }, timeoutMs);

    chrome.tabs.onUpdated.addListener(listener);

    chrome.tabs.get(tabId)
      .then((tab) => {
        if (!settled && tab && tab.status === 'complete') {
          cleanup();
          resolve();
        }
      })
      .catch((error) => {
        if (!settled) {
          cleanup();
          reject(error);
        }
      });
  });
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function sendToContentWithRetries(tabId, payload, maxRetries = 8, delayMs = 600) {
  return new Promise((resolve, reject) => {
    let attempt = 0;

    const runAttempt = () => {
      attempt += 1;
      chrome.tabs.sendMessage(tabId, payload, (response) => {
        const err = chrome.runtime.lastError;

        if (err) {
          if (attempt < maxRetries) {
            setTimeout(runAttempt, delayMs);
            return;
          }
          reject(new Error(`Could not reach content script after ${attempt} attempts: ${err.message}`));
          return;
        }

        if (!response) {
          if (attempt < maxRetries) {
            setTimeout(runAttempt, delayMs);
            return;
          }
          reject(new Error('No response from content script'));
          return;
        }

        if (response.success === false) {
          if (response.errorCode === 'LOGIN_REQUIRED') {
            reject(new Error(`LOGIN_REQUIRED: ${response.error || 'Login required'}`));
            return;
          }
          reject(new Error(response.error || 'Content script failed to add item'));
          return;
        }

        resolve(response);
      });
    };

    runAttempt();
  });
}

async function savePendingRequest(data) {
  await chrome.storage.local.set({ [PENDING_KEY]: data });
}

async function getPendingRequest() {
  const stored = await chrome.storage.local.get([PENDING_KEY]);
  return stored[PENDING_KEY] || null;
}

async function clearPendingRequest() {
  await chrome.storage.local.remove([PENDING_KEY]);
}

async function openTescoLogin(tabId) {
  const loginUrl = 'https://www.tesco.com/account/login/en-GB/';
  if (tabId) {
    await chrome.tabs.update(tabId, { url: loginUrl, active: true });
    return;
  }
  await chrome.tabs.create({ url: loginUrl, active: true });
}

function initPendingResumeWatcher() {
  chrome.tabs.onUpdated.addListener(async (tabId, changeInfo, tab) => {
    if (changeInfo.status !== 'complete' || !tab || !tab.url) return;
    if (!tab.url.includes('tesco.com')) return;

    const pending = await getPendingRequest();
    if (!pending) return;
    if ((pending.retailer || '').toLowerCase() !== 'tesco') return;
    if (resumeInProgress) return;

    resumeInProgress = true;

    try {
      const loginState = await sendToContentWithRetries(
        tabId,
        { action: 'CHECK_LOGIN_STATE' },
        6,
        500
      );

      if (!loginState || !loginState.signedIn) {
        resumeInProgress = false;
        return;
      }

      await handleAddToCart(pending);
      await clearPendingRequest();

      chrome.runtime.sendMessage({
        action: 'STATUS_UPDATE',
        status: 'success',
        data: { retailer: 'Tesco', product: pending.productName }
      });
    } catch (error) {
      console.error('Auto-resume after login failed:', error);
    } finally {
      resumeInProgress = false;
    }
  });
}

// Get retailer URL pattern for matching
function getRetailerPattern(retailer) {
  const patterns = {
    'tesco': '*://www.tesco.com/*',
    'dunnes': '*://www.dunnesstores.com/*',
    'supervalu': '*://shop.supervalu.ie/*',
    'lidl': '*://www.lidl.ie/*',
    'aldi': '*://www.aldi.ie/*',
    'amazon': '*://www.amazon.co.uk/*',
    'ebay': '*://www.ebay.ie/*',
    'currys': '*://www.currys.ie/*'
  };
  return patterns[retailer.toLowerCase()] || '*://*/*';
}

// Get retailer search URL
function getRetailerSearchUrl(retailer, productName) {
  const query = encodeURIComponent(productName);
  const urls = {
    'tesco': `https://www.tesco.com/groceries/en-IE/search?query=${query}`,
    'dunnes': `https://www.dunnesstores.com/groceries/search?q=${query}`,
    'supervalu': `https://shop.supervalu.ie/shopping/search?q=${query}`,
    'lidl': `https://www.lidl.ie/search?q=${query}`,
    'aldi': `https://www.aldi.ie/search?text=${query}`,
    'amazon': `https://www.amazon.co.uk/s?k=${query}`,
    'ebay': `https://www.ebay.ie/sch/i.html?_nkw=${query}`,
    'currys': `https://www.currys.ie/ieen/search-keywords/xx_xx_xx_xx_xx/${query}/xx-criteria.html`
  };
  return urls[retailer.toLowerCase()] || `https://www.google.com/search?q=${query}`;
}

// Listen for external messages (from web page)
chrome.runtime.onMessageExternal.addListener((message, sender, sendResponse) => {
  console.log('External message received:', message);
  
  if (message.action === 'ADD_TO_CART') {
    handleAddToCart(message.data)
      .then(result => sendResponse({ success: true, result }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true;
  }
});

console.log('Cart automation extension background script loaded');
