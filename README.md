# SupportSense AI - Customer Support Copilot

SupportSense AI is a full-stack customer support assistant that combines conversational AI, RAG-based grounding, and automated ticket intelligence in a production-oriented workflow.

## Features
- Conversational support assistant with session-aware chat
- Retrieval-Augmented Generation (RAG) using Pinecone
- Ticket intent detection and urgency classification
- Automated ticket creation and routing
- Authentication with token-based session management
- Ticket dashboard with live ticket list
- CSV-based persistence for lightweight local deployment

## Tech Stack
- Frontend: React, TypeScript, Vite, Zustand, TailwindCSS, Axios
- Backend: Flask, Flask-CORS
- AI/LLM: LangChain, Groq, HuggingFace Embeddings, Pinecone
- Storage: CSV files + token persistence JSON

## Repository Structure
```text
SupportSense AI - Customer Support Copilot/
├── app.py
├── backend/
│   ├── ai/
│   ├── api/
│   ├── auth/
│   ├── chat/
│   └── storage/
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── store/
│   │   ├── styles/
│   │   └── types/
│   └── package.json
├── config/
│   └── settings.py
├── data/
│   ├── users.csv
│   ├── chat_sessions.csv
│   ├── chat_messages.csv
│   ├── tickets.csv
│   └── tokens.json
├── docs/
│   ├── ARCHITECTURE.md
│   └── API_DOCUMENTATION.md
└── src/
    ├── components/
    └── utils/
```

## Prerequisites
- Python 3.10+
- Node.js 18+
- npm
- Pinecone, Groq, HuggingFace API credentials in `.env`

## Installation
### 1. Backend dependencies
```bash
pip install -r requirements.txt
```

### 2. Frontend dependencies
```bash
cd frontend
npm install
```

## Environment Variables
Create `.env` at repo root with required secrets (example):
```env
PINECONE_API_KEY=...
GROQ_API_KEY=...
HF_API_KEY=...
```

Optional runtime overrides:
```env
APP_HOST=0.0.0.0
APP_PORT=8000
APP_DEBUG=true
PINECONE_INDEX_NAME=rough
RETRIEVER_K=5
RETRIEVER_SCORE_THRESHOLD=0.7
TOKEN_EXPIRY_HOURS=24
```

## Run Backend
```bash
python app.py
```

Backend default URL: `http://127.0.0.1:8000`

## Run Frontend
```bash
cd frontend
npm run dev
```

Frontend default URL: `http://127.0.0.1:5173`

## Full Stack Helper Script (Windows)
```bash
run_full_stack.bat
```

## Example API Usage
### Health
```bash
curl http://127.0.0.1:8000/api/health
```

### Signup
```bash
curl -X POST http://127.0.0.1:8000/api/signup \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@example.com","password":"secret123"}'
```

### Chat
```bash
curl -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"input":"My parcel is delayed, create a ticket","structured":true}'
```

## Screenshots
Add project screenshots here:
- Login page
- Chat interface
- Ticket dashboard
- Session history view

## Additional Documentation
- Architecture: `docs/ARCHITECTURE.md`
- API Reference: `docs/API_DOCUMENTATION.md`

## License
This project is provided for demo and hackathon usage.
