
"use strict";

// JARVIS webpage reader.
// This script only reads the currently active webpage.

function getJarvisPageContent() {
    const title = document.title || "";

    const text = document.body
        ? document.body.innerText.slice(0, 20000)
        : "";

    return {
        success: true,
        title: title,
        url: window.location.href,
        text: text
    };
}

// Avoid registering the listener more than once.
if (!globalThis.jarvisContentScriptReady) {
    globalThis.jarvisContentScriptReady = true;

    chrome.runtime.onMessage.addListener(
        (message, sender, sendResponse) => {
            if (message?.action === "READ_PAGE") {
                try {
                    sendResponse(getJarvisPageContent());
                } catch (error) {
                    sendResponse({
                        success: false,
                        error: error.message
                    });
                }
            }

            return true;
        }
    );
}
