# 🧬 AI-First CRM — HCP Log Interaction Screen

> A split-screen CRM where the **left panel** is a read-only structured interaction form and the **right panel** is an AI chat assistant.  
> **Critical rule:** the form is never manually editable — only the AI assistant can populate or edit its fields.

![UI Screenshot](docs/ui-screenshot.png)

---

## 📑 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Data Flow](#data-flow)
- [The 5 AI Tools](#the-5-ai-tools)
- [Database Schema](#database-schema)
- [Setup & Installation](#setup--installation)
- [Running the App](#running-the-app)
- [Usage Examples](#usage-examples)
- [Environment Variables](#environment-variables)
- [Troubleshooting](#troubleshooting)

---

## Overview

This application is an **AI-first CRM** screen for logging Healthcare Professional (HCP) interactions.  
Instead of manually filling forms, users describe interactions in **natural language**, and the AI structures it into a CRM record.

### Key Principles

| Principle | Description |
|-----------|-------------|
| 🔒 **Form is read-only** | No input elements. Users can never type into form fields directly |
| 🤖 **AI-driven** | LangGraph agent with Groq LLM extracts, edits, validates, and retrieves data |
| 🔄 **Delta edits** | Edit tool changes only the mentioned fields, keeping everything else intact |
| 🛡️ **Fallback mode** | If LLM is unreachable, local regex-based extraction keeps the app functional |

---

## Architecture

### High-Level Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                        BROWSER                                 │
│  ┌─────────────────────┐    ┌─────────────────────────────┐   │
│  │   📋 Form Panel      │    │   💬 Chat Panel              │   │
│  │   (Read-Only)        │    │   (User Input)               │   │
│  │                      │    │                              │   │
│  │  HCP Name: Dr.Sharma│    │  User: "Met Dr. Sharma..."   │   │
│  │  Date: 2026-03-23   │    │  AI: "✅ Logged interaction"  │   │
│  │  Type: Meeting      │    │                              │   │
│  │  Topics: OncoBoost  │    │  [Suggestion Chips]          │   │
│  │  Sentiment: Positive│    │  [___________________][Send] │   │
│  └────────┬────────────┘    └──────────────┬──────────────┘   │
│           │ Redux Store                     │ API Call          │
└───────────┼─────────────────────────────────┼──────────────────┘
            │                                 │
            │         POST /api/chat          │
            │◄────────────────────────────────┘
            │
┌───────────┼────────────────────────────────────────────────────┐
│  BACKEND  │                                                    │
│           ▼                                                    │
│  ┌─────────────────┐                                          │
│  │   FastAPI App    │                                          │
│  │   /api/chat      │                                          │
│  └────────┬─────────┘                                          │
│           │                                                    │
│           ▼                                                    │
│  ┌─────────────────────────────────────────┐                  │
│  │        LangGraph StateGraph             │                  │
│  │                                         │                  │
│  │  ┌──────────────┐                      │                  │
│  │  │Intent Detector│──┐                  │                  │
│  │  └──────────────┘  │                   │                  │
│  │                     ▼                   │                  │
│  │  ┌─────────────────────────────────┐   │                  │
│  │  │         Tool Router             │   │                  │
│  │  │                                 │   │                  │
│  │  │  log ─ edit ─ suggest ─ validate│   │                  │
│  │  │            retrieve             │   │                  │
│  │  └─────────────┬───────────────────┘   │                  │
│  └────────────────┼───────────────────────┘                  │
│                   │                                           │
│         ┌─────────┼──────────┐                               │
│         ▼                    ▼                                │
│  ┌──────────────┐   ┌──────────────┐                        │
│  │  Groq LLM    │   │  PostgreSQL  │                        │
│  │  gemma2-9b   │   │  (Database)  │                        │
│  └──────────────┘   └──────────────┘                        │
└────────────────────────────────────────────────────────────────┘
```

### LangGraph Agent Flow

```
User Message
     │
     ▼
┌──────────────┐
│   Intent     │ ◄── LLM classifies intent (or keyword fallback)
│  Detector    │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ Tool Router  │ ◄── Routes to 1 of 5 tools
└──────┬───────┘
       │
       ├──► log_interaction      → Extract ALL fields from text
       ├──► edit_interaction     → Delta update (only changed fields)
       ├──► suggest_followups    → Generate follow-up actions
       ├──► validate_data        → Check for missing fields
       └──► retrieve_interaction → Search past interactions in DB
              │
              ▼
       ┌──────────────┐
       │  JSON Result  │ → { form_delta, assistant_message }
       └──────────────┘
              │
              ▼
       Redux Dispatch → Form Re-renders
```

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | React 19 | UI components |
| **State Mgmt** | Redux Toolkit | Single source of truth for form + chat |
| **Bundler** | Vite 8 | Fast dev server with HMR |
| **HTTP Client** | Axios | API calls with timeout |
| **Backend** | FastAPI | REST API server |
| **AI Agent** | LangGraph | Stateful agent orchestration |
| **LLM** | Groq (gemma2-9b-it) | Fast LLM inference |
| **ORM** | SQLAlchemy | Database abstraction |
| **Database** | PostgreSQL | Persistent storage |
| **Font** | Google Inter | Typography |

---

## Project Structure

```
HCP Log Interaction Screen/
│
├── 📄 README.md                          ◄ You are here
│
├── 🖥️ frontend/                          ◄ React + Redux + Vite
│   ├── index.html                        # Entry HTML (Google Inter font)
│   ├── vite.config.js                    # Vite config + API proxy
│   ├── package.json                      # Dependencies
│   │
│   └── src/
│       ├── main.jsx                      # React entry point
│       ├── App.jsx                       # Root component (Redux Provider)
│       ├── index.css                     # Full design system (dark theme)
│       │
│       ├── components/
│       │   ├── Layout.jsx                # Split-screen container
│       │   ├── FormPanel.jsx             # Read-only form (11 fields)
│       │   └── ChatPanel.jsx             # Chat UI + Redux dispatch
│       │
│       ├── store/
│       │   ├── store.js                  # Combined Redux store
│       │   ├── interactionSlice.js       # Form state management
│       │   └── chatSlice.js              # Chat history management
│       │
│       └── services/
│           └── api.js                    # Axios API layer (120s timeout)
│
├── ⚙️ backend/                            ◄ FastAPI + LangGraph + Groq
│   ├── requirements.txt                  # Python dependencies
│   ├── .env                              # API keys (gitignored)
│   ├── .env.example                      # Template for .env
│   │
│   └── app/
│       ├── __init__.py
│       ├── main.py                       # FastAPI app + CORS + startup
│       ├── config.py                     # Settings (Pydantic BaseSettings)
│       ├── database.py                   # SQLAlchemy engine + session
│       ├── models.py                     # Interaction ORM model
│       ├── schemas.py                    # Pydantic request/response models
│       │
│       ├── routes/
│       │   ├── __init__.py
│       │   └── chat.py                   # POST /api/chat, GET /api/interactions
│       │
│       └── agent/
│           ├── __init__.py
│           ├── state.py                  # AgentState TypedDict
│           ├── prompts.py                # All LLM prompt templates
│           ├── tools.py                  # 5 tool implementations + fallbacks
│           └── graph.py                  # LangGraph StateGraph + router
```

---

## Data Flow

### Step-by-Step: What Happens When You Send a Message

```
Step 1: USER types "Met Dr. Sharma today, discussed OncoBoost Phase III,
        she seemed positive, shared the efficacy brochure"

Step 2: ChatPanel.jsx dispatches → Axios POST /api/chat
        Payload: { message, history, current_form_state }

Step 3: FastAPI routes/chat.py receives request
        → Calls run_agent(message, form_state, db_session)

Step 4: LangGraph graph.py executes:
        ┌─────────────────────────────────────┐
        │ a) Intent Detector node             │
        │    LLM prompt: "Classify intent"    │
        │    Result: "log_new"                │
        │                                     │
        │ b) Tool Router                      │
        │    "log_new" → log_tool node        │
        │                                     │
        │ c) log_interaction tool             │
        │    LLM prompt: "Extract fields"     │
        │    Result: {                        │
        │      hcp_name: "Dr. Sharma",        │
        │      date: "2026-03-23",            │
        │      interaction_type: "Meeting",   │
        │      topics: "OncoBoost Phase III", │
        │      sentiment: "Positive",         │
        │      materials: ["efficacy brochure"]│
        │    }                                │
        └─────────────────────────────────────┘

Step 5: Backend saves to PostgreSQL, returns JSON response

Step 6: ChatPanel.jsx receives response:
        → dispatch(setAllFields(response.form_delta))
        → dispatch(addMessage({ role: 'assistant', content: ... }))

Step 7: FormPanel.jsx re-renders with populated fields
        (HCP Name: "Dr. Sharma", Date: "2026-03-23", etc.)
```

---

## The 5 AI Tools

### Tool 1: `log_interaction` (Mandatory)

| Property | Value |
|----------|-------|
| **Trigger** | User describes a new interaction |
| **LLM Action** | Extract ALL fields from free-text |
| **Redux Action** | `setAllFields` (replaces entire form) |
| **DB Action** | INSERT new interaction record |
| **Example** | *"Met Dr. Sharma today, discussed OncoBoost Phase III"* |

### Tool 2: `edit_interaction` (Mandatory)

| Property | Value |
|----------|-------|
| **Trigger** | User wants to correct/change specific fields |
| **LLM Action** | Generate delta JSON (only changed fields) |
| **Redux Action** | `patchFields` (merge, don't replace) |
| **DB Action** | UPDATE only modified columns |
| **Example** | *"Actually the name was Dr. Patel and sentiment was negative"* |

### Tool 3: `suggest_followups`

| Property | Value |
|----------|-------|
| **Trigger** | User asks for next steps |
| **LLM Action** | Generate 2-4 context-aware suggestions |
| **Redux Action** | `patchFields` (updates followups field) |
| **Example** | *"Suggest follow-up actions based on this interaction"* |

### Tool 4: `validate_data`

| Property | Value |
|----------|-------|
| **Trigger** | User wants to check form completeness |
| **LLM Action** | Detect missing/inconsistent fields |
| **Redux Action** | `highlightMissing` (visual indicators) |
| **Example** | *"Validate the current form for missing fields"* |

### Tool 5: `retrieve_interaction`

| Property | Value |
|----------|-------|
| **Trigger** | User wants to see past interactions |
| **LLM Action** | Parse search criteria from text |
| **Redux Action** | `setAllFields` (loads retrieved record) |
| **DB Action** | SELECT with filters, ORDER BY date DESC |
| **Example** | *"Show me my last interaction with Dr. Smith"* |

---

## Database Schema

### `interactions` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer (PK) | Auto-increment primary key |
| `hcp_name` | String(200) | Healthcare professional name |
| `date` | Date | Interaction date |
| `time` | String(50) | Time of interaction |
| `interaction_type` | String(50) | Meeting, Call, Email, Conference |
| `attendees` | ARRAY(String) | List of attendees |
| `topics` | Text | Discussion topics |
| `materials` | ARRAY(String) | Shared materials |
| `samples` | ARRAY(String) | Distributed samples |
| `sentiment` | String(50) | Positive, Neutral, Negative |
| `outcomes` | Text | Meeting outcomes |
| `followups` | Text | Follow-up actions |
| `created_at` | DateTime | Record creation timestamp |
| `updated_at` | DateTime | Last update timestamp |

---

## Setup & Installation

### Prerequisites

| Requirement | Version | Check Command |
|------------|---------|---------------|
| Node.js | v18+ | `node -v` |
| Python | 3.10+ | `python --version` |
| PostgreSQL | 13+ | `psql --version` |
| Groq API Key | — | [console.groq.com/keys](https://console.groq.com/keys) |

### Step 1: Clone & Navigate

```bash
cd "HCP Log Interaction Screen"
```

### Step 2: Configure Environment

```bash
# Copy the example env file
cp backend/.env.example backend/.env

# Edit with your actual values
# Set your Groq API key and PostgreSQL credentials
```

Your `.env` should look like:

```ini
GROQ_API_KEY=gsk_your_actual_key_here
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/hcp_crm
```

### Step 3: Create PostgreSQL Database

```sql
-- Connect to PostgreSQL
psql -U postgres

-- Create the database
CREATE DATABASE hcp_crm;

-- Verify
\l
```

### Step 4: Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### Step 5: Install Frontend Dependencies

```bash
cd frontend
npm install
```

---

## Running the App

### Start Both Servers

Open **two terminals**:

**Terminal 1 — Backend (FastAPI):**

```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

Expected output:

```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
```

**Terminal 2 — Frontend (Vite):**

```bash
cd frontend
npm run dev
```

Expected output:

```
VITE v8.0.1 ready in 600ms
➜  Local: http://localhost:5173/
```

### Open the App

Navigate to **http://localhost:5173** in your browser.

---

## Usage Examples

### 1. Log a New Interaction

Type in the chat:

> "Met Dr. Sharma today at City Hospital, discussed OncoBoost Phase III trial results, she seemed positive about the efficacy data, shared the clinical brochure and left 2 sample packs"

**Result:** Form auto-populates with:
- HCP Name: Dr. Sharma
- Date: (today's date)
- Type: Meeting
- Topics: OncoBoost Phase III trial results
- Sentiment: Positive
- Materials: clinical brochure
- Samples: 2 sample packs

### 2. Edit Specific Fields

> "Actually the doctor's name was Dr. Patel and the sentiment was neutral"

**Result:** Only HCP Name and Sentiment update — all other fields stay intact.

### 3. Get Follow-up Suggestions

> "Suggest follow-up actions"

**Result:** AI generates 2-4 context-aware next steps based on the current form.

### 4. Validate the Form

> "Check if the form is complete"

**Result:** AI highlights missing required and recommended fields.

### 5. Retrieve Past Interaction

> "Show me my last interaction with Dr. Smith"

**Result:** Fetches and displays the most recent matching record from the database.

---

## Environment Variables

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `GROQ_API_KEY` | Yes | API key from [Groq Console](https://console.groq.com/keys) | `gsk_cO5pveR...` |
| `DATABASE_URL` | Yes | PostgreSQL connection string | `postgresql://postgres:pass@localhost:5432/hcp_crm` |

> **Note:** If the Groq API is unreachable (firewall, no internet), the app automatically falls back to local regex-based extraction. All tools will still function with basic NLP.

---

## Troubleshooting

### Common Issues

| Issue | Cause | Fix |
|-------|-------|-----|
| Chat gets stuck / loading forever | Groq API unreachable | Check internet/firewall. App falls back to local mode after 15-20s timeout. |
| `'NoneType' has no attribute 'rollback'` | DB session lost in LangGraph | Fixed via thread-local storage. Pull latest code. |
| Port 8000 already in use | Stale Python process | `taskkill /F /PID <pid>` (Windows) or `kill <pid>` (Linux) |
| Port 5173 already in use | Stale Node process | Use `npx vite --port 3000` instead |
| `ModuleNotFoundError` | Missing Python deps | Run `pip install -r requirements.txt` |
| CORS errors in browser | Backend not running | Ensure FastAPI is running on port 8000 |

### Checking API Key

```python
# Quick test script
python -c "
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
llm = ChatGroq(api_key='YOUR_KEY', model_name='gemma2-9b-it')
print(llm.invoke([HumanMessage(content='Say hi')]).content)
"
```

---

## LLM Models

| Model | Role | Provider |
|-------|------|----------|
| `gemma2-9b-it` | Primary model | Groq (free tier) |
| `llama-3.3-70b-versatile` | Fallback model | Groq (free tier) |
| Local regex/NLP | Emergency fallback | Built-in (no API needed) |

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Send chat message → AI processes → returns form updates |
| `GET` | `/api/interactions` | List all logged interactions |
| `GET` | `/api/interactions/{id}` | Get a specific interaction by ID |

### POST /api/chat — Request

```json
{
  "message": "Met Dr. Sharma today, discussed OncoBoost",
  "history": [],
  "current_form_state": {},
  "current_interaction_id": null
}
```

### POST /api/chat — Response

```json
{
  "tool_used": "log_interaction",
  "form_delta": {
    "hcp_name": "Dr. Sharma",
    "date": "2026-03-23",
    "interaction_type": "Meeting",
    "topics": "OncoBoost",
    "sentiment": null,
    "attendees": [],
    "materials": [],
    "samples": []
  },
  "assistant_message": "✅ Logged interaction with Dr. Sharma. 5 field(s) still need information.",
  "interaction_id": "1"
}
```

---

## Design System

| Token | Value |
|-------|-------|
| **Font** | Inter (Google Fonts) |
| **Theme** | Dark mode |
| **Background** | `#0a0f1c` → `#1a1f36` gradient |
| **Cards** | Glassmorphism (`rgba(255,255,255,0.03)`, blur) |
| **Primary** | `#7c3aed` (purple) |
| **Success** | `#10b981` (green) |
| **Error** | `#ef4444` (red) |
| **Border Radius** | 12px (cards), 24px (chips) |
| **Animations** | Fade-in, slide-up, pulse, shimmer |

---

## License

This project is for educational and demonstration purposes.

---

<p align="center">
  Built with ❤️ using React + FastAPI + LangGraph + Groq
</p>
