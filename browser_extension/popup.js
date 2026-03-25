// Popup script for Cart Assistant extension
document.addEventListener('DOMContentLoaded', init);

function init() {
  // Load activity history
  loadActivityHistory();
  
  // Set up button listeners
  document.getElementById('open-app').addEventListener('click', openApp);
  document.getElementById('clear-history').addEventListener('click', clearHistory);
  document.getElementById('settings').addEventListener('click', openSettings);
  
  // Listen for status updates from background
  chrome.runtime.onMessage.addListener((message) => {
    if (message.action === 'STATUS_UPDATE') {
      handleStatusUpdate(message);
    }
  });
}

function openApp() {
  chrome.tabs.create({ url: 'http://127.0.0.1:8000' });
}

function loadActivityHistory() {
  chrome.storage.local.get(['activityHistory'], (result) => {
    const history = result.activityHistory || [];
    displayActivity(history);
  });
}

function displayActivity(history) {
  const listElement = document.getElementById('activity-list');
  
  if (history.length === 0) {
    listElement.innerHTML = '<div class="empty-state">No recent cart additions</div>';
    return;
  }
  
  listElement.innerHTML = history.slice(0, 5).map(item => `
    <div class="pending-item">
      <div class="pending-product">${item.product}</div>
      <div class="pending-retailer">
        ${item.status === 'success' ? '✅' : '⚠️'} ${item.retailer} - ${item.timestamp}
      </div>
    </div>
  `).join('');
}

function handleStatusUpdate(message) {
  const { status, data } = message;
  
  // Add to activity history
  chrome.storage.local.get(['activityHistory'], (result) => {
    const history = result.activityHistory || [];
    history.unshift({
      product: data.product,
      retailer: data.retailer,
      status: status,
      timestamp: new Date().toLocaleTimeString(),
      date: new Date().toISOString()
    });
    
    // Keep only last 20 items
    if (history.length > 20) {
      history.splice(20);
    }
    
    chrome.storage.local.set({ activityHistory: history }, () => {
      loadActivityHistory();
    });
  });
  
  // Update status text
  const statusText = document.getElementById('status-text');
  if (status === 'success') {
    statusText.textContent = `✅ Added to ${data.retailer}`;
    setTimeout(() => {
      statusText.textContent = 'Active';
    }, 3000);
  } else {
    statusText.textContent = `⚠️ Failed: ${data.error}`;
    setTimeout(() => {
      statusText.textContent = 'Active';
    }, 5000);
  }
}

function clearHistory() {
  if (confirm('Clear all activity history?')) {
    chrome.storage.local.set({ activityHistory: [] }, () => {
      loadActivityHistory();
    });
  }
}

function openSettings() {
  alert('Settings coming soon! Configure auto-add preferences, retailer priorities, and more.');
}
