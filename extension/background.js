/* background.js: LureLens service worker.
   Adds the right-click item "Check this link with LureLens" on links.
   When it is clicked, the link is saved in session storage (memory only,
   cleared when the browser closes) and the popup opens to check it.
   The check itself (the call to the API) happens in the popup. */

const MENU_ID = "lurelens-check-link";

// Create the menu item once, when the extension is installed or updated
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: MENU_ID,
    title: "Check this link with LureLens",
    contexts: ["link"],
  });
});

chrome.contextMenus.onClicked.addListener((info) => {
  if (info.menuItemId === MENU_ID && info.linkUrl) checkLink(info.linkUrl);
});

function checkLink(url) {
  // Save the link first; the popup reads it when it opens (or when it changes)
  chrome.storage.session.set({ pendingUrl: url });
  // Open the popup (Chrome 127+). If that is not possible, put a mark on the
  // toolbar icon so the user can click it to see the result.
  const open = chrome.action.openPopup ? chrome.action.openPopup() : Promise.reject(new Error("no openPopup"));
  open.catch(() => {
    chrome.action.setBadgeBackgroundColor({ color: "#FAFAFA" });
    chrome.action.setBadgeTextColor?.({ color: "#000000" });
    chrome.action.setBadgeText({ text: "1" });
    chrome.action.setTitle({ title: "LureLens: click to see the link check" });
  });
}
