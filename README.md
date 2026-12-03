# JARVIS AI

**An Intelligent AI-Powered Personal Assistant**

JARVIS AI is a Python-based personal assistant designed to bring together artificial intelligence, voice interaction, long-term memory, multi-agent intelligence, and desktop automation in one application.

The goal is to build a smart assistant that can understand user requests, remember useful information, perform computer tasks with permission, and provide an interactive dashboard experience.

## Features

- **AI Intelligence:** AI-powered conversations and request handling.
- **Long-Term Memory:** Stores and recalls useful information across conversations.
- **Multi-Agent System:** Specialized agents for different tasks, with automatic agent selection.
- **Voice Assistant:** Speech recognition and text-to-speech interaction.
- **Desktop Automation:** Open applications, manage files and folders, and perform computer tasks.
- **Permission-Based Actions:** Requests user approval before performing sensitive computer operations.
- **Web Dashboard:** Browser-based interface built with FastAPI, Uvicorn, HTML, CSS, and JavaScript.
- **Desktop Dashboard:** Tkinter-based graphical interface.
- **Research Tools:** Web search and information-gathering capabilities.
- **Error Handling:** Retry and recovery mechanisms for supported AI service errors.

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python 3.11 |
| AI | Google Gemini, Google GenAI SDK |
| Backend | FastAPI, Uvicorn |
| Desktop UI | Tkinter |
| Web UI | HTML, CSS, JavaScript |
| Voice | SpeechRecognition, Faster-Whisper |
| Text-to-Speech | Windows System.Speech |
| Automation | PyAutoGUI |
| Testing | Python unittest |
| Database | SQLite |
| Version Control | Git, GitHub |

## Project Structure

```text
JARVIS-AI/
│
├── agents/          # Specialized AI agents
├── app/             # Application entry points and controllers
├── core/            # Core AI and application logic
├── data/            # Local application data
├── exports/         # User workspace
├── logs/            # Application logs
├── memory/          # Long-term memory functionality
├── tests/           # Automated tests
├── tools/           # Automation and utility tools
├── ui/
│   └── web/         # Web dashboard
├── voice/           # Voice assistant components
│
├── .env.example     # Environment configuration template
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/princeparvez3/JARVIS-AI.git
```

### 2. Open the Project Directory

```bash
cd JARVIS-AI
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate the Virtual Environment

**Windows:**

```bash
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

## ⚙️ Configuration

1. Create a local `.env` file from the example:

```bash
copy .env.example .env
```

2. Open `.env` and configure your AI provider and API key.

Example:

```env
JARVIS_APP_NAME=JARVIS AI
JARVIS_LOG_LEVEL=INFO
AI_PROVIDER=gemini

GEMINI_API_KEY=your_gemini_api_key
OPENAI_API_KEY=
```

**Important:** Keep your actual API keys inside your local `.env` file. Never upload secrets or API keys to GitHub.

## Running JARVIS

### Desktop Application

```bash
python -m app.main
```

### Voice Assistant

```bash
python -m app.voice_jarvis
```

### Web Dashboard

```bash
python -m ui.web.server
```

After starting the web server, open:

```text
http://127.0.0.1:8000
```

## Running Tests

Run the automated test suite:

```bash
python -m unittest discover -s tests -v
```

## Security

JARVIS AI includes permission-based controls for sensitive desktop operations.

- Sensitive actions require user approval.
- File operations are restricted to the designated workspace where applicable.
- Local environment files and secrets should remain outside version control.
- Review automation permissions before allowing computer actions.

## Project Roadmap

JARVIS AI is under active development.

Planned improvements include:

- More advanced multi-step desktop automation.
- Improved safety and permission controls.
- Enhanced application management.
- A more futuristic and interactive dashboard.
- Further improvements to AI intelligence and user experience.

## Contributions

Suggestions, bug reports, and contributions are welcome.

If you find an issue or have an idea for improvement, feel free to open a GitHub Issue.

## Author

**Prince Parvez**

GitHub: [@princeparvez3](https://github.com/princeparvez3)

Project: [JARVIS-AI](https://github.com/princeparvez3/JARVIS-AI)

---

**Built with Python, AI, and a vision to create an intelligent personal assistant.** 🚀
