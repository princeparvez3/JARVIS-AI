
"use strict";

const JARVIS_API = "http://127.0.0.1:8000";

document.addEventListener("DOMContentLoaded", async () => {
    const connectionStatus = document.getElementById("connection-status");
    const pairingStatus = document.getElementById("pairing-status");
    const pairButton = document.getElementById("pair-button");
    const readPageButton = document.getElementById("read-page-button");
    const pageResult = document.getElementById("page-result");

    async function checkConnection() {
        try {
            const response = await fetch(`${JARVIS_API}/api/status`);

            if (!response.ok) {
                throw new Error("Backend unavailable");
            }

            connectionStatus.textContent = "JARVIS Connected";
            return true;

        } catch (error) {
            connectionStatus.textContent = "JARVIS Disconnected";
            pairingStatus.textContent = "Backend connection unavailable";
            return false;
        }
    }

    async function verifyPairing() {
        const stored = await chrome.storage.local.get("jarvisPairingToken");
        const token = stored.jarvisPairingToken;

        if (!token) {
            pairingStatus.textContent = "Not paired";
            return false;
        }

        try {
            const response = await fetch(
                `${JARVIS_API}/api/extension/status`,
                {
                    method: "GET",
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            );

            if (!response.ok) {
                throw new Error("Pairing expired");
            }

            pairingStatus.textContent = "Extension Paired";
            pairButton.textContent = "Re-pair with JARVIS";
            return true;

        } catch (error) {
            pairingStatus.textContent = "Pairing expired - Pair again";
            return false;
        }
    }

    async function pairWithJarvis() {
        pairButton.disabled = true;
        pairButton.textContent = "Pairing...";

        try {
            const connected = await checkConnection();

            if (!connected) {
                throw new Error("JARVIS backend is not running.");
            }

            const randomBytes = new Uint8Array(32);
            crypto.getRandomValues(randomBytes);

            const token = Array.from(randomBytes)
                .map(byte => byte.toString(16).padStart(2, "0"))
                .join("");

            const response = await fetch(
                `${JARVIS_API}/api/extension/pair`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({ token })
                }
            );

            if (!response.ok) {
                throw new Error(`Pairing failed (${response.status})`);
            }

            await chrome.storage.local.set({
                jarvisPairingToken: token
            });

            pairingStatus.textContent = "Extension Paired";
            pairButton.textContent = "Re-pair with JARVIS";

        } catch (error) {
            pairingStatus.textContent = error.message;
            pairButton.textContent = "Try Pairing Again";

        } finally {
            pairButton.disabled = false;
        }
    }

    async function readCurrentPage() {
        readPageButton.disabled = true;
        pageResult.textContent = "Reading current webpage...";

        try {
            const isPaired = await verifyPairing();

            if (!isPaired) {
                throw new Error("Pair the extension with JARVIS first.");
            }

            const result = await chrome.runtime.sendMessage({
                action: "READ_ACTIVE_TAB"
            });

            if (!result || !result.success) {
                throw new Error(
                    result?.error || "Could not read webpage."
                );
            }

            pageResult.textContent =
                `Title: ${result.title}\n\n` +
                `URL: ${result.url}\n\n` +
                `Content:\n${result.text}`;

        } catch (error) {
            pageResult.textContent = `Error: ${error.message}`;

        } finally {
            readPageButton.disabled = false;
        }
    }

    pairButton.addEventListener("click", pairWithJarvis);
    readPageButton.addEventListener("click", readCurrentPage);

    const connected = await checkConnection();

    if (connected) {
        await verifyPairing();
    }
});
