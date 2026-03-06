# SupportSense AI API Documentation

Base URL (local): `http://127.0.0.1:8000`

## Authentication
Protected endpoints require:
- Header: `Authorization: Bearer <token>`

## Endpoints

### GET `/api/health`
Checks API health.

Response:
```json
{
  "status": "healthy",
  "service": "SupportSense AI",
  "version": "1.0.0",
  "timestamp": "2026-03-06T10:00:00"
}
```

### POST `/api/signup`
Registers a new user and returns auth token.

Request:
```json
{
  "username": "john",
  "email": "john@example.com",
  "password": "secret123"
}
```

Response:
```json
{
  "success": true,
  "user": {
    "user_id": "user_xxx",
    "username": "john",
    "email": "john@example.com"
  },
  "token": "token_value"
}
```

### POST `/api/login`
Authenticates a user.

Request:
```json
{
  "email": "john@example.com",
  "password": "secret123"
}
```

Response:
```json
{
  "success": true,
  "user": {
    "user_id": "user_xxx",
    "username": "john",
    "email": "john@example.com"
  },
  "token": "token_value"
}
```

### POST `/api/chat`
Processes a chat message and returns structured AI response.

Request:
```json
{
  "input": "My order is delayed, create a ticket",
  "session_id": "session_abc123",
  "structured": true
}
```

Response (example):
```json
{
  "success": true,
  "session_id": "session_abc123",
  "category": "Delivery",
  "urgency": "HIGH",
  "summary": "Customer inquiry about delivery: My order is delayed",
  "draft_reply": "Support ticket created successfully...",
  "response": "Support ticket created successfully...",
  "routing": "Logistics Team",
  "confidence": "Medium",
  "requires_clarification": false,
  "ticket_created": true,
  "ticket_id": "TKT-20260306-ABC12345",
  "status": "OPEN"
}
```

### GET `/api/chat/history`
Returns chat history for authenticated user.

Query params:
- `session_id` (optional)
- `limit` (optional, default `50`)

Auth: Required

Response:
```json
{
  "success": true,
  "history": [
    {
      "message_id": "msg_xxx",
      "role": "user",
      "content": "Where is my order?",
      "created_at": "2026-03-06T10:10:00"
    }
  ],
  "count": 1
}
```

### GET `/api/chat/sessions`
Returns sessions for authenticated user.

Auth: Required

Response:
```json
{
  "success": true,
  "sessions": [
    {
      "session_id": "session_abc123",
      "created_at": "2026-03-06T10:00:00",
      "is_active": true,
      "message_count": 12
    }
  ],
  "count": 1
}
```

### GET `/api/tickets`
Returns tickets for current user.

Auth options:
- Preferred: Bearer token
- Fallback: `?user_id=<id>` query parameter

Response:
```json
{
  "success": true,
  "tickets": [
    {
      "ticket_id": "TKT-20260306-ABC12345",
      "user_id": "user_xxx",
      "session_id": "session_abc123",
      "category": "Delivery",
      "urgency": "HIGH",
      "summary": "Customer inquiry about delivery...",
      "status": "OPEN",
      "assigned_team": "Logistics Team",
      "created_at": "2026-03-06T10:15:00",
      "resolved_at": null
    }
  ],
  "count": 1
}
```

### POST `/api/logout`
Invalidates current token.

Auth: Required

Response:
```json
{
  "success": true,
  "message": "Logged out successfully"
}
```

## Error Format
Most endpoints return errors in this structure:
```json
{
  "success": false,
  "error": "Error message"
}
```

## Notes
- Chat responses preserve existing backend response format and fields.
- Ticket IDs use the `TKT-YYYYMMDD-XXXXXXXX` pattern.
- CSV is the persistence layer for local/demo deployment.
