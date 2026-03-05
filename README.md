# Career Chatbot

An AI-powered conversational agent that represents my professional profile to recruiters, potential clients, and collaborators. Built with the [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) and served through a [Gradio](https://www.gradio.app/) chat interface.

## How It Works

The chatbot acts as a digital version of me. It answers questions about my career, skills, education, and projects using context loaded from a set of markdown files at startup. Visitors interact with it through a web-based chat UI.

### Architecture

```
User (Gradio UI)
    │
    ▼
Input Guardrail Agent (gpt-4o-mini)
    │  Classifies whether the message is career-related.
    │  Blocks clearly off-topic requests.
    │
    ▼
Main Agent (gpt-4o-mini)
    │  Answers in character, grounded on context from /files/*.md
    │  Has access to tools ▼
    │
    ├── notify_new_chat        → Push notification on new conversation
    ├── send_message_from_user → Relays a user's message via push notification
    ├── record_unknown_question→ Alerts when the agent can't answer something
    └── get_certificate        → Returns certificate images inline in the chat
```

### Key Features

- **Guardrail agent** — A secondary agent evaluates every incoming message and blocks anything clearly unrelated to a professional conversation, keeping the chatbot on-topic.
- **Push notifications** — Uses [Pushover](https://pushover.net/) to send real-time alerts to my phone when someone starts a chat, sends a message, or asks a question the agent can't answer.
- **Dynamic context** — All career data (profile, education, projects, Q&A) is loaded from markdown files in `files/`, making it easy to update without touching code.
- **Certificate display** — The agent can show course certificates inline using a tool call.

## Setup

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager
- An [OpenAI API key](https://platform.openai.com/api-keys)
- A [Pushover](https://pushover.net/) account (for push notifications)

### Installation

```bash
git clone https://github.com/imbusta/career-chatbot.git
cd career-chatbot
uv sync
```

### Environment Variables

Create a `.env` file in the project root:

```
OPENAI_API_KEY=your-openai-api-key
PUSHOVER_TOKEN=your-pushover-app-token
PUSHOVER_USER=your-pushover-user-key
```

### Context Files

The agent builds its knowledge from markdown files inside the `files/` directory. As en example:

| File | Purpose |
|---|---|
| `profile.md` | Name, location, summary, and work permits |

Certificate images (`.jpg`) in the same directory are served through the Gradio UI when requested.

## Usage

```bash
uv run app.py
```

The Gradio interface will be available at `http://localhost:7860`.

## Adapting This for Yourself

1. Replace the markdown files in `files/` with your own career data.
2. Update the `CERTIFICATES` dictionary in `app.py` if you have different certificates to showcase.
3. Update the `name` attribute in the `Me` class.
4. Adjust the system prompt and guardrail instructions to fit your profile.

## Tech Stack

- **LLM**: GPT-4o-mini via OpenAI Agents SDK
- **UI**: Gradio
- **Notifications**: Pushover
- **Language**: Python 3.12
- **Package Manager**: uv
