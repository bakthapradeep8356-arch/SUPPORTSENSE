# SupportSense AI Architecture

## High-Level Overview
SupportSense AI is a full-stack customer support copilot that combines:
- A React + TypeScript frontend for conversational UI and ticket dashboard
- A Flask backend API for auth, chat orchestration, and ticket lifecycle
- A Retrieval-Augmented Generation (RAG) pipeline using Pinecone + LangChain + Groq
- CSV-based persistence for lightweight local deployment

## Architecture Diagram
```mermaid
flowchart LR
    U[User] --> FE[Frontend React App]
    FE -->|HTTP /api/*| BE[Flask API Layer]

    BE --> AUTH[Auth Module]
    BE --> CHAT[Chat Service]
    BE --> TKT[Ticket Operations]

    CHAT --> CLS[Ticket Classifier]
    CHAT --> URG[Urgency Detector]
    CHAT --> RAG[Response Generator]

    RAG --> RET[Retriever]
    RET --> VDB[(Pinecone Vector Index)]
    RAG --> LLM[Groq LLM]

    AUTH --> CSV[(CSV Database)]
    CHAT --> CSV
    TKT --> CSV

    CSV --> DATA[(data/*.csv)]
```

## Frontend to Backend Flow
1. User authenticates with `/api/signup` or `/api/login`.
2. Frontend stores bearer token and sends it with API requests.
3. User sends a message via `/api/chat`.
4. Backend returns structured response and optional ticket metadata.
5. If `ticket_created=true`, frontend refreshes `/api/tickets`.

## RAG Pipeline
1. Input text is classified (category + routing) and urgency-scored.
2. Backend retrieves contextual documents from Pinecone with similarity threshold.
3. LLM generates grounded response from retrieved context.
4. If retrieval context is weak or absent, backend returns safe fallback clarification response.

## Ticket Intelligence System
- Deterministic ticket intent detection is applied before LLM response completion.
- Ticket auto-creation is based on:
  - Explicit ticket request
  - High urgency
  - Medium urgency with immediate-attention flags
- Tickets are stored in `data/tickets.csv` with status, routing team, urgency, and timestamps.

## Authentication System
- Token-based auth with `Authorization: Bearer <token>`.
- Token issuance at signup/login.
- Token persistence in `data/tokens.json`.
- Protected endpoints use middleware validation (`require_auth`).

## Storage Layer
CSV files in `data/`:
- `users.csv`
- `chat_sessions.csv`
- `chat_messages.csv`
- `tickets.csv`
- `tokens.json`

## Configuration
Runtime settings are centralized in `config/settings.py` for:
- Host/port/debug
- Retriever threshold and k
- Pinecone index name
- Token expiry and token file path

## Reliability Guardrails
- JSON NaN/Infinity sanitization before HTTP serialization
- Safe fallback response when retrieval is insufficient
- Session ownership checks
- Ticket retrieval auth fallback (`Bearer` token or `user_id` query for resilience)
