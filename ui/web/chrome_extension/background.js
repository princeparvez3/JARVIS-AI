
"use strict";

console.log("JARVIS Browser Extension service worker loaded.");

// Read content from the currently active Chrome tab.
async function readActiveTab() {
    // Find the active tab in Chrome.
    const tabs = await chrome.tabs.query({
        active: true
    });

    const tab = tabs[0];

    if (!tab) {
        throw new Error(
            "Chrome did not return an active tab."
        );
    }

    if (!tab.id) {
        throw new Error(
            "Active tab ID is unavailable."
        );
    }

    if (!tab.url) {
        throw new Error(
            "Active tab URL is unavailable."
        );
    }

    // Allow only normal HTTP and HTTPS webpages.
    if (
        !tab.url.startsWith("http://") &&
        !tab.url.startsWith("https://")
    ) {
        throw new Error(
            "JARVIS cannot read Chrome internal pages or restricted tabs."
        );
    }

    // Inject the content script into the active tab.
    try {
        await chrome.scripting.executeScript({
            target: {
                tabId: tab.id
            },
            files: ["content.js"]
        });
    } catch (error) {
        throw new Error(
            `Could not access webpage: ${error.message}`
        );
    }

    // Request visible webpage content.
    let result;

    try {
        result = await chrome.tabs.sendMessage(
            tab.id,
            {
                action: "READ_PAGE"
            }
        );
    } catch (error) {
        throw new Error(
            `Could not communicate with webpage: ${error.message}`
        );
    }

    if (!result || !result.success) {
        throw new Error(
            result?.error || "Could not read webpage content."
        );
    }

    return result;
}


// Handle requests from the extension popup.
chrome.runtime.onMessage.addListener(
    (message, sender, sendResponse) => {

        if (message?.action === "READ_ACTIVE_TAB") {

            readActiveTab()
                .then(result => {
                    sendResponse(result);
                })
                .catch(error => {
                    console.error(
                        "JARVIS Browser Error:",
                        error
                    );

                    sendResponse({
                        success: false,
                        error: error.message
                    });
                });

            return true;
        }

        return false;
    }
);
