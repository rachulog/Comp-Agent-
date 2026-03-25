console.log('Amazon cart automation content script loaded');

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'FIND_PRODUCT_LINK') {
    findBestProductLink(message.productName, message.specs)
      .then((productUrl) => sendResponse({ success: true, productUrl }))
      .catch((error) => sendResponse({ success: false, error: error.message }));
    return true;
  }

  if (message.action === 'ADD_CURRENT_PRODUCT_TO_CART') {
    addCurrentAmazonProductToCart(message.productName)
      .then((result) => {
        sendResponse({ success: true, message: result });
        chrome.runtime.sendMessage({
          action: 'CART_ADDED_SUCCESS',
          data: { retailer: 'Amazon', product: message.productName }
        });
      })
      .catch((error) => {
        sendResponse({ success: false, error: error.message });
        chrome.runtime.sendMessage({
          action: 'CART_ADDED_FAILURE',
          data: { retailer: 'Amazon', product: message.productName, error: error.message }
        });
      });
    return true;
  }

  if (message.action === 'FIND_AND_ADD_TO_CART') {
    findAndAddToCart(message.productName, message.price, message.specs)
      .then((result) => {
        sendResponse({ success: true, message: result });
        chrome.runtime.sendMessage({
          action: 'CART_ADDED_SUCCESS',
          data: { retailer: 'Amazon', product: message.productName }
        });
      })
      .catch((error) => {
        sendResponse({ success: false, error: error.message });
        chrome.runtime.sendMessage({
          action: 'CART_ADDED_FAILURE',
          data: { retailer: 'Amazon', product: message.productName, error: error.message }
        });
      });
    return true;
  }
});

async function findAndAddToCart(productName, targetPrice, specs) {
  if (isAmazonProductPage()) {
    return addCurrentAmazonProductToCart(productName);
  }

  const productUrl = await findBestProductLink(productName, specs);
  if (productUrl && productUrl !== 'NO_MATCH') {
    throw new Error('Amazon search result found. Please retry; the extension will open the product page first.');
  }

  throw new Error('Could not find a matching Amazon product result');
}

async function findBestProductLink(productName, specs) {
  await waitForReady();
  await sleep(1500);

  if (isAmazonProductPage()) {
    return window.location.href;
  }

  const queryWords = buildQueryWords(productName, specs);
  const resultCards = Array.from(document.querySelectorAll('[data-component-type="s-search-result"]'));

  if (resultCards.length === 0) {
    const directLink = document.querySelector('h2 a.a-link-normal, a.a-link-normal.s-no-outline');
    if (directLink?.href) {
      return sanitizeAmazonUrl(directLink.href);
    }
    return 'NO_MATCH';
  }

  const scoredCards = resultCards
    .map((card, index) => {
      const titleElement = card.querySelector('h2 a span, h2 span');
      const linkElement = card.querySelector('h2 a.a-link-normal, a.a-link-normal.s-no-outline');
      const title = normalizeText(titleElement?.textContent || card.innerText || '');
      const priceText = normalizeText(card.querySelector('.a-price .a-offscreen')?.textContent || '');
      const rawScore = similarityScore(title, queryWords) + similarityScore(priceText, queryWords) * 0.1;
      const sponsored = isSponsoredCard(card);
      const score = rawScore - (sponsored ? 2 : 0);
      return {
        index,
        score,
        rawScore,
        sponsored,
        title,
        url: sanitizeAmazonUrl(linkElement?.href || '')
      };
    })
    .filter((entry) => !!entry.url)
    .sort((a, b) => {
      if (b.score !== a.score) return b.score - a.score;
      if (a.sponsored !== b.sponsored) return a.sponsored ? 1 : -1;
      return a.index - b.index;
    });

  const nonSponsoredBest = scoredCards.find((entry) => !entry.sponsored && entry.rawScore > 0);
  const best = nonSponsoredBest || scoredCards.find((entry) => entry.rawScore > 0) || scoredCards[0];
  if (!best || best.score <= 0) {
    return 'NO_MATCH';
  }

  return best.url;
}

async function addCurrentAmazonProductToCart(productName) {
  await waitForReady();
  await sleep(1200);

  if (!isAmazonProductPage()) {
    throw new Error('Amazon add-to-cart works on the product page, but the tab is still on search results.');
  }

  await trySelectAmazonVariations(buildQueryWords(productName));

  await expandBuyingOptionsIfNeeded();

  const addButton = findVisibleElement([
    '#add-to-cart-button',
    'input[name="submit.add-to-cart"]',
    '#desktop_qualifiedBuyBox #add-to-cart-button',
    '#buybox input[name="submit.add-to-cart"]',
    '#freshAddToCartButton input',
    '#newAccordionRow input[name="submit.add-to-cart"]'
  ]);

  if (!addButton) {
    const variantSelector = findVisibleElement([
      '#native_dropdown_selected_size_name',
      '#native_dropdown_selected_style_name',
      '#native_dropdown_selected_color_name',
      '#inline-twister-expanded-dimension-text-size_name',
      '#twister .a-dropdown-container'
    ]);

    if (variantSelector) {
      throw new Error('Amazon needs a size, colour, or style selection before the item can be added to cart.');
    }

    throw new Error('Could not find the Amazon Add to Basket button on this product page.');
  }

  await clickElement(addButton);
  await sleep(1800);

  if (amazonCartConfirmed()) {
    return `✅ Added "${productName}" to Amazon cart`;
  }

  const sidebarButton = findVisibleElement([
    '#attachSiNoCoverage input',
    '#attach-close_sideSheet-link',
    '#attach-sidesheet-view-cart-button'
  ]);

  if (sidebarButton) {
    return `✅ Added "${productName}" to Amazon cart`;
  }

  return `✅ Attempted to add "${productName}" to Amazon cart`;
}

async function expandBuyingOptionsIfNeeded() {
  const buyingOptionsButton = findVisibleElement([
    '#buybox-see-all-buying-choices',
    'a[href*="/gp/offer-listing"]',
    '#desktop_qualifiedBuyBox a[href*="offer-listing"]'
  ]);

  if (!buyingOptionsButton) return;

  const addButton = findVisibleElement(['#add-to-cart-button', 'input[name="submit.add-to-cart"]']);
  if (addButton) return;

  await clickElement(buyingOptionsButton);
  await sleep(1500);
}

async function trySelectAmazonVariations(queryWords) {
  if (!Array.isArray(queryWords) || queryWords.length === 0) return;

  const selectIds = [
    'native_dropdown_selected_size_name',
    'native_dropdown_selected_color_name',
    'native_dropdown_selected_style_name'
  ];

  for (const selectId of selectIds) {
    const select = document.getElementById(selectId);
    if (!select || select.tagName !== 'SELECT') continue;

    const selectedText = normalizeText(select.options[select.selectedIndex]?.textContent || '');
    if (selectedText && !selectedText.includes('select')) continue;

    const matchingOption = Array.from(select.options).find((option) => {
      const optionText = normalizeText(option.textContent || '');
      if (!option.value || option.disabled) return false;
      if (optionText.includes('select')) return false;
      return queryWords.some((word) => optionText.includes(word));
    });

    if (matchingOption) {
      select.value = matchingOption.value;
      select.dispatchEvent(new Event('change', { bubbles: true }));
      await sleep(1200);
    }
  }

  const swatchContainers = Array.from(document.querySelectorAll('[id^="variation_"], #twister .a-button-group, #twister .twisterSlotDiv'));
  for (const container of swatchContainers) {
    const choices = Array.from(container.querySelectorAll('li, button, .a-button, img[alt], span[title]'));
    const bestChoice = choices.find((choice) => {
      if (!isVisible(choice)) return false;
      if (choice.classList?.contains('swatchUnavailable')) return false;

      const choiceText = normalizeText(
        choice.getAttribute('title') ||
        choice.getAttribute('aria-label') ||
        choice.getAttribute('alt') ||
        choice.textContent ||
        ''
      );

      return queryWords.some((word) => choiceText.includes(word));
    });

    if (bestChoice) {
      await clickElement(bestChoice);
      await sleep(1000);
    }
  }
}

function amazonCartConfirmed() {
  const confirmationSelectors = [
    '#attach-added-to-cart-message',
    '#NATC_SMART_WAGON_CONF_MSG_SUCCESS',
    '#sw-atc-confirmation',
    '[data-csa-c-content-id="atc-message-success"]'
  ];

  if (findVisibleElement(confirmationSelectors)) {
    return true;
  }

  const cartCount = document.querySelector('#nav-cart-count, #attach-accessory-cart-total-string');
  const cartText = (cartCount?.textContent || '').trim();
  return /^\d+$/.test(cartText) && Number(cartText) > 0;
}

function isAmazonProductPage() {
  return /\/dp\//.test(window.location.pathname) || /\/gp\/product\//.test(window.location.pathname);
}

function sanitizeAmazonUrl(url) {
  if (!url) return '';

  try {
    const parsed = new URL(url, window.location.origin);
    const match = parsed.pathname.match(/\/(dp|gp\/product)\/([A-Z0-9]{10})/i);
    if (match) {
      return `${window.location.origin}/${match[1]}/${match[2]}`;
    }
    parsed.search = '';
    parsed.hash = '';
    return parsed.toString();
  } catch {
    return url;
  }
}

function isSponsoredCard(card) {
  if (!card) return false;

  const sponsoredBadge = card.querySelector(
    '[aria-label*="Sponsored" i], span.s-sponsored-label-text, [data-component-type="sp-sponsored-result"]'
  );
  if (sponsoredBadge) return true;

  const cardText = normalizeText(card.innerText || '');
  return cardText.includes('sponsored');
}

function buildQueryWords(productName, specs) {
  const values = [productName];

  if (specs && typeof specs === 'object') {
    Object.values(specs).forEach((value) => {
      if (typeof value === 'string') values.push(value);
    });
  }

  return normalizeText(values.join(' '))
    .split(' ')
    .filter((word) => word.length > 1);
}

function similarityScore(text, queryWords) {
  let score = 0;
  for (const word of queryWords) {
    if (text.includes(word)) score += 1;
  }
  return score;
}

function normalizeText(value) {
  return String(value || '')
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function findVisibleElement(selectors) {
  for (const selector of selectors) {
    const element = document.querySelector(selector);
    if (element && isVisible(element) && !element.disabled) {
      return element;
    }
  }
  return null;
}

function isVisible(element) {
  if (!element) return false;
  const style = window.getComputedStyle(element);
  if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') {
    return false;
  }
  const rect = element.getBoundingClientRect();
  return rect.width > 0 && rect.height > 0;
}

async function clickElement(element) {
  element.scrollIntoView({ behavior: 'smooth', block: 'center' });
  await sleep(450);
  element.dispatchEvent(new MouseEvent('mouseover', { bubbles: true }));
  element.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
  element.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
  element.click();
}

function waitForReady() {
  return new Promise((resolve) => {
    if (document.readyState === 'complete' || document.readyState === 'interactive') {
      resolve();
      return;
    }
    window.addEventListener('load', () => resolve(), { once: true });
  });
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
