# Marketing Pipeline Service

Event-driven marketing message orchestration system for fintech applications.

## Quick Start

### With uv (recommended)

```bash
cp .env.example .env

# Install dependencies
uv sync

# Run the service
uv run uvicorn main:app --reload
```

### With pip

```bash
cp .env.example .env

# Install dependencies
pip install -e .

# Run the service
.venv/bin/uvicorn main:app --reload
```

**Server will start at:** `http://localhost:8000`  
**API documentation:** `http://localhost:8000/docs`

## Messaging Rules

The service implements 4 configurable messaging rules:

### 1. WELCOME_EMAIL
- **Trigger:** `signup_completed` event
- **Condition:** `user_traits.marketing_opt_in == true`
- **Channel:** email
- **Suppression:** Once per user (lifetime)

### 2. BANK_LINK_NUDGE_SMS
- **Trigger:** `link_bank_success` event
- **Condition:** Signup occurred within last 24 hours
- **Channel:** SMS
- **Suppression:** None

### 3. INSUFFICIENT_FUNDS_EMAIL
- **Trigger:** `payment_failed` event
- **Condition:** `properties.failure_reason == "INSUFFICIENT_FUNDS"`
- **Channel:** email
- **Suppression:** Once per calendar day (UTC)

### 4. HIGH_RISK_ALERT
- **Trigger:** `payment_failed` event
- **Condition:** `properties.attempt_number >= 3, 9, 27, 81...` (exponential thresholds)
- **Channel:** internal_alert
- **Suppression:** Built into threshold logic

## API Examples

### POST /events - Signup Event

```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "u_12345",
    "event_type": "signup_completed",
    "event_timestamp": "2025-12-23T10:00:00Z",
    "user_traits": {
      "email": "maria@example.com",
      "marketing_opt_in": true
    }
  }'
```

**Response:**
```json
{
  "event_id": 1,
  "messages": [
    {
      "message_id": 1,
      "template_name": "welcome_email",
      "channel": "email",
      "message_type": "send",
      "reason": "User signed up with marketing consent"
    }
  ]
}
```

---

### POST /events - Bank Link Event

```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "u_12345",
    "event_type": "link_bank_success",
    "event_timestamp": "2025-12-23T12:00:00Z",
    "properties": {}
  }'
```

**Response:**
```json
{
  "event_id": 2,
  "messages": [
    {
      "message_id": 2,
      "template_name": "bank_link_nudge_sms",
      "channel": "sms",
      "message_type": "send",
      "reason": "Bank linked within 24h of signup - you're almost ready to pay your rent"
    }
  ]
}
```

---

### POST /events - Payment Failed (triggers 2 rules)

```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "u_12345",
    "event_type": "payment_failed",
    "event_timestamp": "2025-12-23T15:30:00Z",
    "properties": {
      "amount": 1425.00,
      "attempt_number": 3,
      "failure_reason": "INSUFFICIENT_FUNDS"
    }
  }'
```

**Response:**
```json
{
  "event_id": 3,
  "messages": [
    {
      "message_id": 3,
      "template_name": "insufficient_funds_email",
      "channel": "email",
      "message_type": "send",
      "reason": "Payment failed: insufficient funds (amount: $1425.0, attempt: 3)"
    },
    {
      "message_id": 4,
      "template_name": "high_risk_alert",
      "channel": "internal_alert",
      "message_type": "send",
      "reason": "HIGH RISK: Payment attempt #3 failed (INSUFFICIENT_FUNDS) - escalation threshold reached"
    }
  ]
}
```

---

### GET /audit/{user_id} - View Audit Trail

**Get all events:**

```bash
curl http://localhost:8000/audit/u_12345
```

**With pagination:**

```bash
# First 10 events
curl "http://localhost:8000/audit/u_12345?limit=10&offset=0"

# Next 10 events
curl "http://localhost:8000/audit/u_12345?limit=10&offset=10"

# First 50 events
curl "http://localhost:8000/audit/u_12345?limit=50"
```

**Response:**
```json
[
  {
    "event": {
      "event_id": 1,
      "user_id": "u_12345",
      "event_type": "signup_completed",
      "event_timestamp": "2025-12-23T10:00:00+00:00",
      "properties": {},
      "user_traits": {
        "email": "maria@example.com",
        "marketing_opt_in": true
      }
    },
    "messages": [
      {
        "message_id": 1,
        "event_id": 1,
        "user_id": "u_12345",
        "message_type": "send",
        "template_name": "welcome_email",
        "channel": "email",
        "timestamp": "2025-12-23T10:00:01+00:00",
        "reason": "User signed up with marketing consent"
      }
    ]
  },
  {
    "event": {
      "event_id": 3,
      "user_id": "u_12345",
      "event_type": "payment_failed",
      "event_timestamp": "2025-12-23T15:30:00+00:00",
      "properties": {
        "amount": 1425.0,
        "attempt_number": 3,
        "failure_reason": "INSUFFICIENT_FUNDS"
      },
      "user_traits": {}
    },
    "messages": [
      {
        "message_id": 3,
        "event_id": 3,
        "user_id": "u_12345",
        "message_type": "send",
        "template_name": "insufficient_funds_email",
        "channel": "email",
        "timestamp": "2025-12-23T15:30:01+00:00",
        "reason": "Payment failed: insufficient funds (amount: $1425.0, attempt: 3)"
      },
      {
        "message_id": 4,
        "event_id": 3,
        "user_id": "u_12345",
        "message_type": "send",
        "template_name": "high_risk_alert",
        "channel": "internal_alert",
        "timestamp": "2025-12-23T15:30:01+00:00",
        "reason": "HIGH RISK: Payment attempt #3 failed (INSUFFICIENT_FUNDS) - escalation threshold reached"
      }
    ]
  }
]
```

## Architecture

### Technology Stack
- **Framework:** FastAPI
- **Database:** SQLite (async via aiosqlite)
- **ORM:** SQLAlchemy 2.0 (async)
- **Validation:** Pydantic v2

### Project Structure

```
messages_service/
├── main.py                      # Application entry point
├── rules_config.yaml            # Active rules configuration
├── src/
│   ├── routers/
│   │   ├── events.py           # POST /events endpoint
│   │   └── audit.py            # GET /audit/{user_id} endpoint
│   └── app/
│       ├── models.py           # Pydantic models (API layer)
│       ├── db/
│       │   ├── db_init.py      # Database connection
│       │   ├── models.py       # SQLAlchemy models (tables)
│       │   └── storage.py      # Data access layer
│       ├── event_rules/
│       │   ├── rules_engine.py # Rules evaluation engine
│       │   └── rules/          # Rule implementations
│       └── message_service.py  # Message sending (stub)
```

### Design Patterns
- **Strategy Pattern:** Each rule is a separate class
- **Declarative Configuration:** Rules activated via YAML

## Future Improvements

### 1. Message Status Tracking with Queue System

**Current Implementation:**
- Messages marked as "sent" immediately (stub)
- No visibility into actual send status

**Proposed Enhancement:**

Add message status lifecycle:

```python
class MessageStatus(Enum):
    PENDING = "pending"        # Created, queued for sending
    SENDING = "sending"        # Being sent to provider
    SENT = "sent"             # Successfully delivered
    FAILED = "failed"         # Send failed (permanent)
    RETRY = "retry"           # Send failed (will retry)
    SUPPRESSED = "suppressed" # Intentionally not sent
```

**Implementation Steps:**

1. **Add status field to MessageDB:**
```python
class MessageDB(Base):
    status = Column(String, default="pending")
    sent_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
```

2. **Implement message queue:**
   - Use RabbitMQ
   - Decouple message creation from sending
   - Enable horizontal scaling of workers

### 2. Additional Enhancements

**Provider Integration:**
- Integrate real Iterable/Braze APIs
- Support multiple providers per channel
- Provider failover logic

## Design Decisions

### Message Reason Field

Each message includes a **required `reason` field** explaining the action taken:
- For **SEND** messages: Why the message was sent
- For **SUPPRESS** messages: Why the message was suppressed

This enables complete audit trail and answers questions like "why didn't Maria get the nudge?"

### Message Types

All messages (sent and suppressed) are stored in the database with a `message_type` field:
- **SEND:** Message was sent (or would be sent in production)
- **SUPPRESS:** Message was intentionally not sent due to de-duplication rules

This provides complete visibility into both actions taken and actions prevented.
