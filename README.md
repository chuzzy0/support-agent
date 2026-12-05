# Axon Tool-Calling Customer Support Agent

Multi-step AI support agent built with OpenAI Function Calling (`gpt-4o-mini`), FastAPI, and Neon PostgreSQL. Automates live order lookups, deterministic return-eligibility checks, and support ticket creation while enforcing company return policies in Python.

## Agent Execution Loop

```text
[Customer Message] ──► POST /agent
                          │
                          ▼
               ┌─────────────────────┐
               │   gpt-4o-mini       │◄──────────┐
               │  (Tool Selection)   │           │ Tool JSON Result
               └──────────┬──────────┘           │
                          │ Tool Call Request    │
                          ▼                      │
        ┌───────────────────────────────────┐    │
        │   Deterministic Python Guardrails │────┘
        │  • check_order_status()           │
        │  • check_return_eligibility()     │
        │  • create_support_ticket()        │
        └─────────────────┬─────────────────┘
                          │ SQL Queries
                          ▼
               ┌─────────────────────┐
               │   Neon PostgreSQL   │
               │ (orders & tickets)  │
               └─────────────────────┘
```

## Key Engineering Highlights

- **Deterministic Policy Guardrails:** Business rules (14–30 night trial window, delivery status verification, and mattress protector/hygiene requirements) are enforced in Python (`tools.py`) rather than prompt instructions alone.
- **Full Tool-Trace Observability:** Every API response exposes the exact sequence of tools invoked and arguments passed (`tools_called`).

## Automated Evaluation Benchmarks (`evals.py`)

| Metric                      | Score          | Description                                                             |
| :-------------------------- | :------------- | :---------------------------------------------------------------------- |
| **Tool Selection Accuracy** | **100% (4/4)** | Invoked the exact required tool chain per user intent                   |
| **Guardrail Compliance**    | **100% (4/4)** | Blocked ticket creation for expired (>30 days) and <14-day orders       |
| **Answer Accuracy**         | **100% (4/4)** | Quoted exact Naira fees (`₦10,000`), statuses, and generated ticket IDs |

## Local Setup

```bash
git clone [https://github.com/chuzzy0/support-agent.git](https://github.com/chuzzy0/support-agent.git)
cd support-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env  # Add OPENAI_API_KEY and DATABASE_URL

# Seed orders & support_tickets tables in Neon PostgreSQL
python setup_db.py

# Run agent evaluation suite
python evals.py

# Start FastAPI server (Swagger UI at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs))
uvicorn main:app --reload
```

## API Usage (`POST /agent`)

**Request:**

```json
{
  "message": "Check order AX-1001 and open a return ticket. It has a protector and no stains."
}
```

**Response:**

```json
{
  "answer": "Your order AX-1001 (Axon Orthopedic Firm King) was delivered 18 days ago and meets all return requirements. I have created ticket TKT-1; a ₦10,000 Lagos reverse-pickup fee applies.",
  "tools_called": [
    { "tool": "check_order_status", "args": { "order_id": "AX-1001" } },
    {
      "tool": "check_return_eligibility",
      "args": { "order_id": "AX-1001", "is_damaged_or_stained": false }
    },
    {
      "tool": "create_support_ticket",
      "args": {
        "customer_name": "Chinedu Okafor",
        "order_id": "AX-1001",
        "issue_summary": "Return request within 30-night trial"
      }
    }
  ]
}
```
