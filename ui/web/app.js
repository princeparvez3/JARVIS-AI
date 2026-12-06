
document.addEventListener("DOMContentLoaded", () => {

    // =========================================
    // JARVIS BUTTON CLICK RIPPLE EFFECT
    // =========================================

    document.addEventListener("click", (event) => {
        const button = event.target.closest("button");

        if (!button || button.disabled) return;

        const ripple = document.createElement("span");
        ripple.className = "button-ripple";

        const rect = button.getBoundingClientRect();

        const size = Math.max(rect.width, rect.height);

        ripple.style.width = `${size}px`;
        ripple.style.height = `${size}px`;

        ripple.style.left = `${event.clientX - rect.left - size / 2}px`;
        ripple.style.top = `${event.clientY - rect.top - size / 2}px`;

        button.appendChild(ripple);

        ripple.addEventListener("animationend", () => {
            ripple.remove();
        });
    });

    // =========================================
    // JARVIS FUTURISTIC PARTICLE BACKGROUND
    // =========================================

    const particleCanvas = document.getElementById("particle-background");

    if (particleCanvas) {
        const particleContext = particleCanvas.getContext("2d");

        let particles = [];
        let animationFrameId = null;

        const particleCount = 65;
        const connectionDistance = 130;
        const mouse = { x: null, y: null };

        function resizeParticleCanvas() {
            const pixelRatio = Math.min(window.devicePixelRatio || 1, 2);

            particleCanvas.width = window.innerWidth * pixelRatio;
            particleCanvas.height = window.innerHeight * pixelRatio;

            particleCanvas.style.width = `${window.innerWidth}px`;
            particleCanvas.style.height = `${window.innerHeight}px`;

            particleContext.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
        }

        function createParticles() {
            particles = [];

            for (let i = 0; i < particleCount; i++) {
                particles.push({
                    x: Math.random() * window.innerWidth,
                    y: Math.random() * window.innerHeight,
                    radius: Math.random() * 1.8 + 0.7,
                    speedX: (Math.random() - 0.5) * 0.45,
                    speedY: (Math.random() - 0.5) * 0.45
                });
            }
        }

        function animateParticles() {
            const width = window.innerWidth;
            const height = window.innerHeight;

            particleContext.clearRect(0, 0, width, height);

            particles.forEach((particle, index) => {
                particle.x += particle.speedX;
                particle.y += particle.speedY;

                if (particle.x < 0 || particle.x > width) {
                    particle.speedX *= -1;
                }

                if (particle.y < 0 || particle.y > height) {
                    particle.speedY *= -1;
                }

                particleContext.beginPath();
                particleContext.arc(
                    particle.x,
                    particle.y,
                    particle.radius,
                    0,
                    Math.PI * 2
                );

                particleContext.fillStyle = "rgba(0, 190, 255, 0.8)";
                particleContext.fill();

                for (let j = index + 1; j < particles.length; j++) {
                    const other = particles[j];

                    const dx = particle.x - other.x;
                    const dy = particle.y - other.y;
                    const distance = Math.sqrt(dx * dx + dy * dy);

                    if (distance < connectionDistance) {
                        particleContext.beginPath();
                        particleContext.moveTo(particle.x, particle.y);
                        particleContext.lineTo(other.x, other.y);

                        particleContext.strokeStyle =
                            `rgba(0, 170, 255, ${0.18 * (1 - distance / connectionDistance)})`;

                        particleContext.lineWidth = 0.7;
                        particleContext.stroke();
                    }
                }

                if (mouse.x !== null && mouse.y !== null) {
                    const dx = particle.x - mouse.x;
                    const dy = particle.y - mouse.y;
                    const distance = Math.sqrt(dx * dx + dy * dy);

                    if (distance < 150) {
                        particleContext.beginPath();
                        particleContext.moveTo(particle.x, particle.y);
                        particleContext.lineTo(mouse.x, mouse.y);
                        particleContext.strokeStyle = "rgba(0, 220, 255, 0.3)";
                        particleContext.stroke();
                    }
                }
            });

            animationFrameId = requestAnimationFrame(animateParticles);
        }

        window.addEventListener("resize", () => {
            resizeParticleCanvas();
            createParticles();
        });

        window.addEventListener("mousemove", (event) => {
            mouse.x = event.clientX;
            mouse.y = event.clientY;
        });

        window.addEventListener("mouseout", (event) => {
            if (!event.relatedTarget) {
                mouse.x = null;
                mouse.y = null;
            }
        });

        resizeParticleCanvas();
        createParticles();
        animateParticles();
    }
    // =========================================
    // JARVIS ELEMENTS
    // =========================================

    const chatMessages = document.getElementById("chat-messages");
    const messageInput = document.getElementById("message-input");
    const sendButton = document.getElementById("send-button");
    const voiceButton = document.getElementById("voice-button");
    const voiceWaveform = document.getElementById("voice-waveform");
    const agentSelector = document.getElementById("agent-selector");
    const newChatButton = document.getElementById("new-chat-button");
    const chatHistoryList = document.getElementById("chat-history-list");

    const connectionStatus = document.getElementById("connection-status");
    const memoryCount = document.getElementById("memory-count");
    const panelMemoryCount = document.getElementById("panel-memory-count");
    const securityStatus = document.getElementById("security-status");
    const activityStatus = document.getElementById("activity-status");
    const systemInfo = document.getElementById("system-info");
    const aiEngineStatus = document.getElementById("ai-engine-status");
    const modelName = document.getElementById("model-name");
    const rightActivity = document.getElementById("right-activity");
    const activityTimeline = document.getElementById("activity-timeline");
    const clearActivityButton = document.getElementById("clear-activity");

    // Permission modal elements
    const permissionModal = document.getElementById("permission-modal");
    const permissionPrompt = document.getElementById("permission-prompt");
    const permissionAllow = document.getElementById("permission-allow");
    const permissionDeny = document.getElementById("permission-deny");
    const permissionTimer = document.getElementById("permission-timer");

    // =========================================
    // APPLICATION STATE
    // =========================================

    let chatBusy = false;
    let activeChatId = null;
    let activePermissionId = null;
    let permissionSeconds = 120;
    let permissionCountdown = null;
    let permissionPolling = false;
    let speakNextResponse = false;
    let continuousVoiceMode = false;
    let voiceProcessing = false;
    let voiceSilenceTimer = null;
    let voiceAudioContext = null;
    let voiceAnalyser = null;
    let voiceDataArray = null;
    let voiceAnimationFrame = null;
    let voiceSpeechDetected = false;
    let wakeWordActivated = false;
    let voiceInterruptionFrames = 0;
    let voiceInterruptionTriggered = false;

    // =========================================
    // JARVIS SMART REACTIVE ORB CONTROLLER
    // =========================================

    const orbContainer = document.querySelector(".orb-container");

    function setOrbState(state = "idle") {
        if (!orbContainer) return;

        const validStates = [
            "idle",
            "listening",
            "thinking",
            "speaking"
        ];

        if (!validStates.includes(state)) {
            state = "idle";
        }

        orbContainer.classList.remove(
            "state-idle",
            "state-listening",
            "state-thinking",
            "state-speaking"
        );

        orbContainer.classList.add(`state-${state}`);
    }

    // Default Orb state
    setOrbState("idle");

    // =========================================
    // NAVIGATION
    // =========================================

    const navItems = document.querySelectorAll(".nav-item[data-page]");
    const pages = document.querySelectorAll(".page");

    const pageTitles = {
        chat: "AI COMMAND CENTER",
        agents: "AI AGENTS",
        memory: "LONG-TERM MEMORY",
        computer: "COMPUTER CONTROL",
        activity: "SYSTEM ACTIVITY",
        settings: "SYSTEM SETTINGS"
    };

    navItems.forEach((item) => {
        item.addEventListener("click", () => {
            const pageName = item.dataset.page;

            navItems.forEach((nav) => nav.classList.remove("active"));
            pages.forEach((page) => page.classList.remove("active"));

            item.classList.add("active");

            const selectedPage = document.getElementById(`page-${pageName}`);

            if (selectedPage) {
                selectedPage.classList.add("active");
            }

            const pageTitle = document.getElementById("page-title");

            if (pageTitle) {
                pageTitle.textContent =
                    pageTitles[pageName] || pageName.toUpperCase();
            }
        });
    });

    // =========================================
    // CHAT MESSAGE DISPLAY
    // =========================================

    function addMessage(text, sender = "assistant", agentName = null) {
        if (!chatMessages) return;

        const messageElement = document.createElement("div");

        messageElement.className =
            sender === "user"
                ? "message user-message"
                : "message assistant-message";

        // Message avatar
        const avatar = document.createElement("div");
        avatar.className = "message-avatar";
        avatar.textContent = sender === "user" ? "U" : "J";

        // Message content container
        const content = document.createElement("div");
        content.className = "message-content";

        // Message metadata
        const meta = document.createElement("div");
        meta.className = "message-meta";

        const author = document.createElement("span");
        author.className = "message-author";
        author.textContent = sender === "user" ? "YOU" : "JARVIS";

        meta.appendChild(author);

        // Agent badge
        if (sender !== "user" && agentName) {
            const badge = document.createElement("span");
            badge.className = "agent-badge";
            badge.textContent = `${agentName} AGENT`;
            meta.appendChild(badge);
        }

        // Timestamp
        const timestamp = document.createElement("span");
        timestamp.className = "message-time";
        timestamp.textContent = new Date().toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit"
        });

        meta.appendChild(timestamp);

        // Message text
        const messageText = document.createElement("p");
        messageText.textContent = String(text);

        content.appendChild(meta);
        content.appendChild(messageText);

        messageElement.appendChild(avatar);
        messageElement.appendChild(content);

        chatMessages.appendChild(messageElement);

        // Auto scroll
        chatMessages.scrollTop = chatMessages.scrollHeight;

        return messageElement;
    }

    // =========================================
    // CHAT HISTORY MANAGEMENT
    // =========================================

    async function loadChatHistory() {
        if (!chatHistoryList) return;

        try {
            const response = await fetch("/api/chats");

            if (!response.ok) {
                throw new Error("Could not load chat history.");
            }

            const result = await response.json();
            const chats = result.chats || [];

            chatHistoryList.replaceChildren();

            if (chats.length === 0) {
                const emptyMessage = document.createElement("p");
                emptyMessage.className = "chat-history-empty";
                emptyMessage.textContent = "No saved conversations";
                chatHistoryList.appendChild(emptyMessage);
                return;
            }

            chats.forEach((chat) => {
                const item = document.createElement("div");
                item.className = "chat-history-row";

                const chatButton = document.createElement("button");
                chatButton.className = "chat-history-item";
                chatButton.textContent = chat.title;
                chatButton.title = chat.title;

                if (chat.id === activeChatId) {
                    chatButton.classList.add("active");
                }

                chatButton.addEventListener("click", () => {
                    openChat(chat.id);
                });

                const actions = document.createElement("div");
                actions.className = "chat-history-actions";

                const renameButton = document.createElement("button");
                renameButton.textContent = "✎";
                renameButton.title = "Rename chat";
                renameButton.addEventListener("click", () => {
                    renameChat(chat.id, chat.title);
                });

                const deleteButton = document.createElement("button");
                deleteButton.textContent = "×";
                deleteButton.title = "Delete chat";
                deleteButton.addEventListener("click", () => {
                    deleteChat(chat.id);
                });

                actions.append(renameButton, deleteButton);
                item.append(chatButton, actions);
                chatHistoryList.appendChild(item);
            });

        } catch (error) {
            console.error("Chat history error:", error);
        }
    }


    async function openChat(chatId) {
        if (chatBusy) return;

        try {
            const response = await fetch(
                `/api/chats/${encodeURIComponent(chatId)}/messages`
            );

            if (!response.ok) {
                throw new Error("Could not restore conversation.");
            }

            const result = await response.json();

            activeChatId = chatId;
            chatMessages.replaceChildren();

            (result.messages || []).forEach((message) => {
                addMessage(
                    message.content,
                    message.role
                );
            });

            await loadChatHistory();
            updateActivity("Previous conversation restored.");

        } catch (error) {
            addMessage(
                `Chat restore failed: ${error.message}`,
                "assistant"
            );
        }
    }


    async function startNewChat() {
        if (chatBusy) return;

        try {
            const response = await fetch("/api/chats", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    title: "New Chat"
                })
            });

            if (!response.ok) {
                throw new Error("Could not create a new chat.");
            }

            const result = await response.json();

            activeChatId = result.chat_id;
            chatMessages.replaceChildren();

            await loadChatHistory();
            updateActivity("New conversation started.");

            if (messageInput) {
                messageInput.focus();
            }

        } catch (error) {
            addMessage(
                `New chat failed: ${error.message}`,
                "assistant"
            );
        }
    }

        async function renameChat(chatId, currentTitle) {
        const newTitle = prompt("Enter new chat title:", currentTitle);

        if (!newTitle || !newTitle.trim()) return;

        try {
            const response = await fetch(
                `/api/chats/${encodeURIComponent(chatId)}/rename`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        title: newTitle.trim()
                    })
                }
            );

            if (!response.ok) {
                throw new Error("Could not rename chat.");
            }

            await loadChatHistory();
            updateActivity("Conversation renamed.");

        } catch (error) {
            alert(`Rename failed: ${error.message}`);
        }
    }


    async function deleteChat(chatId) {
        const confirmed = confirm(
            "Are you sure you want to delete this conversation?"
        );

        if (!confirmed) return;

        try {
            const response = await fetch(
                `/api/chats/${encodeURIComponent(chatId)}`,
                {
                    method: "DELETE"
                }
            );

            if (!response.ok) {
                throw new Error("Could not delete chat.");
            }

            if (activeChatId === chatId) {
                activeChatId = null;
                chatMessages.replaceChildren();
            }

            await loadChatHistory();
            updateActivity("Conversation deleted.");

        } catch (error) {
            alert(`Delete failed: ${error.message}`);
        }
    }

    // =========================================
    // CHAT ACTIVITY & TYPING INDICATOR
    // =========================================

    function updateActivity(message) {
        if (activityStatus) {
            activityStatus.textContent = message;
        }

        if (rightActivity) {
            rightActivity.textContent = message;
        }
    }


    // =========================================
    // JARVIS TEXT-TO-SPEECH
    // =========================================

    function speakResponse(text) {
        if (!("speechSynthesis" in window)) {
            updateActivity("Browser speech synthesis is not supported.");
            return;
        }

        window.speechSynthesis.cancel();

        const utterance = new SpeechSynthesisUtterance(String(text));

        utterance.lang = "en-US";
        utterance.rate = 1;
        utterance.pitch = 1;
        utterance.volume = 1;

        utterance.onstart = () => {
            updateActivity("JARVIS is speaking...");
            setOrbState("speaking");

            if (continuousVoiceMode) {
                voiceInterruptionFrames = 0;
                voiceInterruptionTriggered = false;
                monitorVoiceInterruption();
            }
        };

        utterance.onboundary = (event) => {
            if (event.name !== "word" || !orbContainer) {
                return;
            }

            orbContainer.classList.remove("voice-reactive");

            void orbContainer.offsetWidth;

            orbContainer.classList.add("voice-reactive");
        };

        utterance.onend = () => {
            updateActivity("Voice response completed.");
            setOrbState("idle");

            if (orbContainer) {
                orbContainer.classList.remove("voice-reactive");
            }

            if (continuousVoiceMode) {
                startVoiceRecording();
            }
        };

        utterance.onerror = () => {
            updateActivity("Voice playback failed.");
            setOrbState("idle");

            if (continuousVoiceMode) {
                startVoiceRecording();
            }
        };

        window.speechSynthesis.speak(utterance);
    }


    // =========================================
    // AGENT ACTIVITY TIMELINE
    // =========================================

    const MAX_ACTIVITY_ITEMS = 50;
    const ACTIVITY_STORAGE_KEY = "jarvis_activity_history";

    let activityHistory = [];

    function saveActivityHistory() {
        try {
            localStorage.setItem(
                ACTIVITY_STORAGE_KEY,
                JSON.stringify(activityHistory)
            );
        } catch (error) {
            console.warn("Could not save activity history:", error);
        }
    }

    function renderActivityTimeline() {
        if (!activityTimeline) return;

        activityTimeline.replaceChildren();

        if (activityHistory.length === 0) {
            const emptyMessage = document.createElement("p");
            emptyMessage.className = "timeline-empty";
            emptyMessage.textContent = "No activity recorded yet.";
            activityTimeline.appendChild(emptyMessage);
            return;
        }

        activityHistory.forEach((item) => {
            const entry = document.createElement("div");
            entry.className = `timeline-item ${item.status}`;

            const marker = document.createElement("div");
            marker.className = "timeline-marker";

            const content = document.createElement("div");
            content.className = "timeline-content";

            const event = document.createElement("div");
            event.className = "timeline-event";
            event.textContent = item.event;

            const meta = document.createElement("div");
            meta.className = "timeline-meta";

            const agent = document.createElement("span");
            agent.className = "timeline-agent";
            agent.textContent = item.agent;

            const time = document.createElement("span");
            time.textContent = item.time;

            const status = document.createElement("span");
            status.className = `timeline-status ${item.status}`;
            status.textContent = item.status.toUpperCase();

            meta.appendChild(agent);
            meta.appendChild(time);
            meta.appendChild(status);

            content.appendChild(event);
            content.appendChild(meta);

            entry.appendChild(marker);
            entry.appendChild(content);

            activityTimeline.appendChild(entry);
        });
    }

    function addTimelineActivity(event, agent = "JARVIS", status = "completed") {
        const activity = {
            id: Date.now() + Math.random(),
            event: String(event),
            agent: String(agent),
            status: status,
            time: new Date().toLocaleTimeString([], {
                hour: "2-digit",
                minute: "2-digit",
                second: "2-digit"
            })
        };

        activityHistory.unshift(activity);

        activityHistory = activityHistory.slice(0, MAX_ACTIVITY_ITEMS);

        saveActivityHistory();
        renderActivityTimeline();

        return activity.id;
    }


    function updateTimelineActivity(id, status, event = null, agent = null) {
        const activity = activityHistory.find((item) => item.id === id);

        if (!activity) return;

        activity.status = status;

        if (event) {
            activity.event = event;
        }

        if (agent) {
            activity.agent = agent;
        }

        saveActivityHistory();
        renderActivityTimeline();
    }


    function clearActivityHistory() {
        activityHistory = [];
        saveActivityHistory();
        renderActivityTimeline();
    }

    function loadActivityHistory() {
        try {
            const saved = localStorage.getItem(ACTIVITY_STORAGE_KEY);

            if (saved) {
                const parsed = JSON.parse(saved);

                if (Array.isArray(parsed)) {
                    activityHistory = parsed.slice(0, MAX_ACTIVITY_ITEMS);
                }
            }
        } catch (error) {
            console.warn("Could not load activity history:", error);
            activityHistory = [];
        }

        renderActivityTimeline();
    }

    if (clearActivityButton) {
        clearActivityButton.addEventListener("click", () => {
            clearActivityHistory();
            updateActivity("Activity history cleared.");
        });
    }

    loadActivityHistory();


    function showTypingIndicator() {
        if (!chatMessages) return null;

        const indicator = document.createElement("div");
        indicator.className = "message assistant-message typing-indicator";
        indicator.id = "jarvis-typing";

        const avatar = document.createElement("div");
        avatar.className = "message-avatar";
        avatar.textContent = "J";

        const content = document.createElement("div");
        content.className = "message-content";

        const label = document.createElement("span");
        label.className = "message-author";
        label.textContent = "JARVIS IS THINKING";

        const dots = document.createElement("div");
        dots.className = "typing-dots";
        dots.innerHTML = "<span></span><span></span><span></span>";

        content.appendChild(label);
        content.appendChild(dots);

        indicator.appendChild(avatar);
        indicator.appendChild(content);

        chatMessages.appendChild(indicator);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        return indicator;
    }

    function removeTypingIndicator() {
        const indicator = document.getElementById("jarvis-typing");

        if (indicator) {
            indicator.remove();
        }
    }

    // =========================================
    // CHAT API
    // =========================================


    async function sendMessage() {
        if (!messageInput || chatBusy) return;

        const message = messageInput.value.trim();

        if (!message) return;

        chatBusy = true;
        setOrbState("thinking");
        messageInput.value = "";

        if (sendButton) {
            sendButton.disabled = true;
        }

        const selectedAgent = agentSelector
            ? agentSelector.value
            : "auto";

        addMessage(message, "user");
        updateActivity("Processing your request...");

        // Record request received
        addTimelineActivity(
            "New chat request received",
            selectedAgent,
            "completed"
        );

        // Record processing state
        const processingActivityId = addTimelineActivity(
            "Agent is processing the request",
            selectedAgent,
            "processing"
        );

        // Show JARVIS typing animation
        showTypingIndicator();

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    message: message,
                    selected_agent: selectedAgent,
                    chat_id: activeChatId
                })
            });

            const result = await response.json();

            if (result.chat_id) {
                activeChatId = result.chat_id;
            }
            await loadChatHistory();

            if (!response.ok) {
                throw new Error(result.detail || "JARVIS request failed.");
            }

            const answer =
                result.answer ||
                result.message ||
                "JARVIS completed the request.";

            const actualAgent = result.agent || selectedAgent;

            addMessage(
                answer,
                "assistant",
                actualAgent
            );

            if (speakNextResponse) {
                speakNextResponse = false;
                speakResponse(answer);
            }

            updateActivity(
                result.agent
                    ? `Last request handled by ${result.agent}`
                    : "Request completed."
            );

            // Update timeline with actual responding agent
            updateTimelineActivity(
                processingActivityId,
                "completed",
                "Agent successfully completed the request",
                actualAgent
            );

        } catch (error) {
            addMessage(
                `Connection error: ${error.message}`,
                "assistant"
            );

            updateActivity("Request failed.");

            // Record failed request
            updateTimelineActivity(
                processingActivityId,
                "failed",
                "Request failed: " + error.message
            );

        } finally {
            removeTypingIndicator();
            chatBusy = false;

            if (!continuousVoiceMode) {
                setOrbState("idle");
            }

            if (sendButton) {
                sendButton.disabled = false;
            }

            if (messageInput) {
                messageInput.focus();
            }

            loadStatus();
        }
    }


    if (sendButton) {
        sendButton.addEventListener("click", sendMessage);
    }

    if (messageInput) {
        messageInput.addEventListener("keydown", (event) => {
            if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                sendMessage();
            }
        });
    }

    // =========================================
    // CONTINUOUS VOICE CONVERSATION
    // =========================================

    let mediaRecorder = null;
    let audioChunks = [];
    let voiceStream = null;

    const VOICE_SILENCE_DURATION = 1400;
    const VOICE_SPEECH_THRESHOLD = 0.02;
    const VOICE_INTERRUPTION_THRESHOLD = 0.04;
    const VOICE_INTERRUPTION_FRAMES_REQUIRED = 10;

    function stopVoiceMonitoring() {
        if (voiceAnimationFrame !== null) {
            cancelAnimationFrame(voiceAnimationFrame);
            voiceAnimationFrame = null;
        }

        if (voiceSilenceTimer !== null) {
            clearTimeout(voiceSilenceTimer);
            voiceSilenceTimer = null;
        }
    }

    function monitorVoiceSilence() {
        if (
            !continuousVoiceMode ||
            !mediaRecorder ||
            mediaRecorder.state !== "recording" ||
            !voiceAnalyser ||
            !voiceDataArray
        ) {
            return;
        }

        voiceAnalyser.getByteTimeDomainData(voiceDataArray);

        let total = 0;

        for (let index = 0; index < voiceDataArray.length; index += 1) {
            const sample = (voiceDataArray[index] - 128) / 128;
            total += sample * sample;
        }

        const rms = Math.sqrt(total / voiceDataArray.length);

        if (rms >= VOICE_SPEECH_THRESHOLD) {
            voiceSpeechDetected = true;

            if (voiceSilenceTimer !== null) {
                clearTimeout(voiceSilenceTimer);
                voiceSilenceTimer = null;
            }
        } else if (voiceSpeechDetected && voiceSilenceTimer === null) {
            voiceSilenceTimer = setTimeout(() => {
                voiceSilenceTimer = null;

                if (
                    continuousVoiceMode &&
                    mediaRecorder &&
                    mediaRecorder.state === "recording"
                ) {
                    updateActivity("Speech detected. Processing...");
                    mediaRecorder.stop();
                }
            }, VOICE_SILENCE_DURATION);
        }

        voiceAnimationFrame = requestAnimationFrame(monitorVoiceSilence);
    }

    function monitorVoiceInterruption() {
        if (
            !continuousVoiceMode ||
            !("speechSynthesis" in window) ||
            !window.speechSynthesis.speaking ||
            !voiceAnalyser ||
            !voiceDataArray ||
            voiceInterruptionTriggered
        ) {
            return;
        }

        voiceAnalyser.getByteTimeDomainData(voiceDataArray);

        let total = 0;

        for (let index = 0; index < voiceDataArray.length; index += 1) {
            const sample = (voiceDataArray[index] - 128) / 128;
            total += sample * sample;
        }

        const rms = Math.sqrt(total / voiceDataArray.length);

        if (rms >= VOICE_INTERRUPTION_THRESHOLD) {
            voiceInterruptionFrames += 1;
        } else {
            voiceInterruptionFrames = 0;
        }

        if (voiceInterruptionFrames >= VOICE_INTERRUPTION_FRAMES_REQUIRED) {
            voiceInterruptionTriggered = true;
            voiceInterruptionFrames = 0;

            stopVoiceMonitoring();
            voiceProcessing = false;
            wakeWordActivated = true;
            window.speechSynthesis.cancel();


            updateActivity("Voice interruption detected. Listening...");

            startVoiceRecording();
            return;
        }

        voiceAnimationFrame = requestAnimationFrame(monitorVoiceInterruption);
    }

    function startVoiceRecording() {
        if (
            !continuousVoiceMode ||
            !voiceStream ||
            voiceProcessing ||
            (mediaRecorder && mediaRecorder.state !== "inactive")
        ) {
            return;
        }

        try {
            audioChunks = [];
            voiceSpeechDetected = false;

            const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
                ? "audio/webm;codecs=opus"
                : "audio/webm";

            const recorder = new MediaRecorder(voiceStream, {
                mimeType: mimeType
            });

            mediaRecorder = recorder;

            recorder.ondataavailable = (event) => {
                if (event.data && event.data.size > 0) {
                    audioChunks.push(event.data);
                }
            };

            recorder.onstop = async () => {
                stopVoiceMonitoring();

                if (!continuousVoiceMode) {
                    audioChunks = [];
                    mediaRecorder = null;
                    voiceProcessing = false;
                    return;
                }

                voiceProcessing = true;
                setOrbState("thinking");

                if (voiceWaveform) {
                    voiceWaveform.classList.remove("active");
                }

                if (voiceButton) {
                    voiceButton.title = "Processing voice...";
                }

                try {
                    const audioBlob = new Blob(audioChunks, {
                        type: recorder.mimeType || "audio/webm"
                    });

                    if (!audioBlob.size) {
                        throw new Error("No audio was recorded.");
                    }

                    updateActivity("Transcribing your voice...");

                    const response = await fetch("/api/voice/transcribe", {
                        method: "POST",
                        headers: {
                            "Content-Type": "audio/webm"
                        },
                        body: audioBlob
                    });

                    const result = await response.json();

                    if (!response.ok) {
                        throw new Error(
                            result.detail || "Voice transcription failed."
                        );
                    }

                    const recognizedText = (result.text || "").trim();

                    if (!recognizedText) {
                        throw new Error("No speech was recognized.");
                    }

                    const normalizedCommand = recognizedText
                        .toLowerCase()
                        .replace(/[.!?,]/g, "")
                        .replace(/^jarvis\s+/, "")
                        .trim();

                    const exitCommands = [
                        "exit",
                        "quit",
                        "goodbye",
                        "good bye",
                        "allah hafiz"
                    ];

                    if (exitCommands.includes(normalizedCommand)) {
                        addMessage(recognizedText, "user");
                        addMessage("Voice conversation ended. Allah Hafiz!");

                        stopVoiceSession();
                        return;
                    }

                    if (continuousVoiceMode) {
                        const wakeMatch = recognizedText.match(
                            /^hey[\s,]+jarvis\b[\s,!.]*/i
                        );

                        if (continuousVoiceMode && messageInput) {
                            const commandText = recognizedText
                                .replace(/^hey[\s,]+jarvis\b[\s,!.]*/i, "")
                                .trim();

                            if (commandText) {
                                messageInput.value = commandText;
                                speakNextResponse = true;
                                wakeWordActivated = false;
                                await sendMessage();
                            }

                            if (!commandText) {
                                addMessage("Hey! Main sun raha hoon. Batayein?", "assistant");
                                updateActivity("Wake word detected. Listening for your command.");
                                return;
                            }

                            if (messageInput) {
                                messageInput.value = commandText;
                                speakNextResponse = true;
                                wakeWordActivated = false;
                                await sendMessage();
                            }

                        } else if (wakeWordActivated && messageInput) {
                            messageInput.value = recognizedText;
                            speakNextResponse = true;
                            wakeWordActivated = false;
                            await sendMessage();

                        } else {
                            updateActivity('Waiting for "Hey JARVIS"...');
                        }
                    }

                } catch (error) {
                    addMessage(
                        `Voice error: ${error.message}`,
                        "assistant"
                    );

                    updateActivity("Voice processing failed.");

                } finally {
                    audioChunks = [];
                    mediaRecorder = null;
                    voiceProcessing = false;

                    if (voiceButton) {
                        voiceButton.title = continuousVoiceMode
                            ? "Stop voice conversation"
                            : "Voice input";
                    }

                    // If no spoken reply is playing, resume listening.
                    // Otherwise the TTS onend handler will resume it.
                    if (
                        continuousVoiceMode &&
                        !(
                            "speechSynthesis" in window &&
                            (
                                window.speechSynthesis.speaking ||
                                window.speechSynthesis.pending
                            )
                        )
                    ) {
                        startVoiceRecording();
                    }
                }
            };

            recorder.onerror = (event) => {
                stopVoiceMonitoring();
                voiceProcessing = false;

                addMessage(
                    `Microphone recording error: ${event.error?.message || "Unknown recording error."
                    }`,
                    "assistant"
                );

                updateActivity("Voice recording failed.");

                if (continuousVoiceMode) {
                    setTimeout(startVoiceRecording, 500);
                }
            };

            recorder.start();
            setOrbState("listening");

            if (voiceWaveform) {
                voiceWaveform.classList.add("active");
            }

            if (voiceButton) {
                voiceButton.title = "Listening — click to stop";
            }

            updateActivity("Listening... Speak now.");

            monitorVoiceSilence();

        } catch (error) {
            voiceProcessing = false;

            addMessage(
                `Microphone error: ${error.message}`,
                "assistant"
            );

            updateActivity("Microphone recording could not start.");

            stopVoiceSession();
        }
    }

    async function startVoiceSession() {
        if (continuousVoiceMode) return;

        try {
            if (
                !navigator.mediaDevices ||
                !navigator.mediaDevices.getUserMedia
            ) {
                throw new Error(
                    "Your browser does not support microphone access."
                );
            }

            if (!("AudioContext" in window || "webkitAudioContext" in window)) {
                throw new Error(
                    "Your browser does not support audio silence detection."
                );
            }

            continuousVoiceMode = true;
            wakeWordActivated = false;

            voiceStream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            // The user may have stopped the session while permission was pending.
            if (!continuousVoiceMode) {
                voiceStream.getTracks().forEach(track => track.stop());
                voiceStream = null;
                return;
            }

            const AudioContextClass =
                window.AudioContext || window.webkitAudioContext;

            voiceAudioContext = new AudioContextClass();
            voiceAnalyser = voiceAudioContext.createAnalyser();
            voiceAnalyser.fftSize = 2048;
            voiceDataArray = new Uint8Array(voiceAnalyser.fftSize);

            const microphoneSource =
                voiceAudioContext.createMediaStreamSource(voiceStream);

            microphoneSource.connect(voiceAnalyser);

            if (voiceAudioContext.state === "suspended") {
                await voiceAudioContext.resume();
            }

            if (!continuousVoiceMode) {
                stopVoiceSession();
                return;
            }

            startVoiceRecording();

        } catch (error) {
            addMessage(
                `Microphone error: ${error.message}`,
                "assistant"
            );

            updateActivity("Microphone unavailable.");
            stopVoiceSession();
        }
    }

    function stopVoiceSession() {
        continuousVoiceMode = false;
        voiceProcessing = false;
        speakNextResponse = false;
        wakeWordActivated = false;
        voiceInterruptionFrames = 0;
        voiceInterruptionTriggered = false;
        voiceInterruptionFrames = 0;
        voiceInterruptionTriggered = false;

        stopVoiceMonitoring();

        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }

        if (mediaRecorder && mediaRecorder.state === "recording") {
            const recorder = mediaRecorder;
            mediaRecorder = null;

            try {
                recorder.stop();
            } catch (error) {
                console.warn("Could not stop voice recorder:", error);
            }
        } else {
            mediaRecorder = null;
        }

        if (voiceStream) {
            voiceStream.getTracks().forEach(track => track.stop());
            voiceStream = null;
        }

        if (voiceAudioContext) {
            voiceAudioContext.close().catch(() => { });
            voiceAudioContext = null;
        }

        voiceAnalyser = null;
        voiceDataArray = null;
        audioChunks = [];

        if (voiceWaveform) {
            voiceWaveform.classList.remove("active");
        }

        if (voiceButton) {
            voiceButton.disabled = false;
            voiceButton.title = "Start voice conversation";
        }

        updateActivity("Voice conversation stopped.");
    }

    if (voiceButton) {
        voiceButton.addEventListener("click", () => {
            if (continuousVoiceMode) {
                stopVoiceSession();
            } else {
                startVoiceSession();
            }
        });

        voiceButton.title = "Start voice conversation";
    }

    // =========================================
    // SYSTEM STATUS API
    // =========================================

    async function loadStatus() {
        try {
            const response = await fetch("/api/status");

            if (!response.ok) {
                throw new Error("Status request failed.");
            }

            const status = await response.json();

            if (connectionStatus) {
                connectionStatus.textContent = "ONLINE";
                connectionStatus.classList.add("online");
                connectionStatus.classList.remove("offline");
            }

            if (aiEngineStatus) {
                aiEngineStatus.textContent =
                    status.ai_available ? "ONLINE" : "OFFLINE";

                aiEngineStatus.classList.toggle(
                    "online",
                    Boolean(status.ai_available)
                );

                aiEngineStatus.classList.toggle(
                    "offline",
                    !status.ai_available
                );
            }

            if (modelName) {
                modelName.textContent =
                    status.model || status.provider || "Unknown";
            }

            const count = status.memory_count ?? 0;

            if (memoryCount) {
                memoryCount.textContent = count;
            }

            if (panelMemoryCount) {
                panelMemoryCount.textContent = count;
            }

            if (securityStatus) {
                securityStatus.textContent =
                    status.security_status || "ACTIVE";
            }

            if (systemInfo) {
                systemInfo.textContent =
                    status.message || "JARVIS system operational.";
            }

        } catch (error) {
            if (connectionStatus) {
                connectionStatus.textContent = "OFFLINE";
                connectionStatus.classList.remove("online");
                connectionStatus.classList.add("offline");
            }

            if (aiEngineStatus) {
                aiEngineStatus.textContent = "DISCONNECTED";
                aiEngineStatus.classList.remove("online");
                aiEngineStatus.classList.add("offline");
            }
        }
    }

    // =========================================
    // PERMISSION MODAL
    // =========================================

    function showPermissionModal(permission) {
        if (!permissionModal || !permissionPrompt) return;

        if (activePermissionId === permission.request_id) return;

        activePermissionId = permission.request_id;
        permissionSeconds = 120;

        permissionPrompt.textContent =
            permission.prompt || "JARVIS is requesting permission.";

        permissionModal.hidden = false;

        if (permissionAllow) {
            permissionAllow.disabled = false;
        }

        if (permissionDeny) {
            permissionDeny.disabled = false;
        }

        updatePermissionTimer();

        clearInterval(permissionCountdown);

        permissionCountdown = setInterval(() => {
            permissionSeconds -= 1;
            updatePermissionTimer();

            if (permissionSeconds <= 0) {
                clearInterval(permissionCountdown);
                closePermissionModal();
            }
        }, 1000);
    }

    function updatePermissionTimer() {
        if (permissionTimer) {
            permissionTimer.textContent =
                `Request expires in ${permissionSeconds} seconds`;
        }
    }

    function closePermissionModal() {
        clearInterval(permissionCountdown);
        permissionCountdown = null;
        activePermissionId = null;

        if (permissionModal) {
            permissionModal.hidden = true;
        }
    }

    // =========================================
    // SEND PERMISSION DECISION
    // =========================================

    async function submitPermissionDecision(approved) {
        if (!activePermissionId) return;

        const requestId = activePermissionId;

        if (permissionAllow) permissionAllow.disabled = true;
        if (permissionDeny) permissionDeny.disabled = true;

        try {
            const response = await fetch(
                `/api/permissions/${encodeURIComponent(requestId)}/decision`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        approved: approved
                    })
                }
            );

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.detail || "Could not submit permission decision."
                );
            }

            updateActivity(
                approved
                    ? "Permission approved by user."
                    : "Permission denied by user."
            );

            closePermissionModal();

        } catch (error) {
            if (permissionTimer) {
                permissionTimer.textContent = error.message;
            }

            if (permissionAllow) permissionAllow.disabled = false;
            if (permissionDeny) permissionDeny.disabled = false;
        }
    }

    if (permissionAllow) {
        permissionAllow.addEventListener("click", () => {
            submitPermissionDecision(true);
        });
    }

    if (permissionDeny) {
        permissionDeny.addEventListener("click", () => {
            submitPermissionDecision(false);
        });
    }

    // =========================================
    // CHECK PENDING PERMISSION REQUESTS
    // =========================================

    async function checkPendingPermission() {
        if (permissionPolling || activePermissionId) return;

        permissionPolling = true;

        try {
            const response = await fetch("/api/permissions/pending");

            if (!response.ok) {
                throw new Error("Permission polling failed.");
            }

            const permission = await response.json();

            if (permission && permission.request_id) {
                showPermissionModal(permission);
            }

        } catch (error) {
            // Retry on the next polling cycle.
        } finally {
            permissionPolling = false;
        }
    }

    // =========================================
    // START JARVIS WEB INTERFACE
    // =========================================

    // Chat history initialization
    if (newChatButton) {
        newChatButton.addEventListener("click", startNewChat);
    }

    loadChatHistory();

    loadStatus();

    setInterval(loadStatus, 10000);
    setInterval(checkPendingPermission, 1000);

    checkPendingPermission();

    updateActivity("JARVIS web interface initialized.");
});
