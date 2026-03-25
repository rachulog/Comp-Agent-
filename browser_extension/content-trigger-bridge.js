console.log('Cart Assistant bridge loaded on localhost');

window.addEventListener('message', (event) => {
  if (event.source !== window) return;

  const payload = event.data || {};
  if (payload.source !== 'cart-assistant-page' || payload.action !== 'ADD_TO_CART') return;

  chrome.runtime.sendMessage(
    {
      action: 'ADD_TO_CART',
      data: payload.data || {}
    },
    (response) => {
      if (chrome.runtime.lastError) {
        window.postMessage(
          {
            source: 'cart-assistant-extension',
            action: 'ADD_TO_CART_RESULT',
            success: false,
            error: chrome.runtime.lastError.message || 'Extension communication failed'
          },
          '*'
        );
        return;
      }

      window.postMessage(
        {
          source: 'cart-assistant-extension',
          action: 'ADD_TO_CART_RESULT',
          success: !!(response && response.success),
          result: response ? response.result : null,
          error: response ? response.error : 'Unknown extension response'
        },
        '*'
      );
    }
  );
});
