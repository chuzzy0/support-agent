from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from agent import run_support_agent

app = FastAPI(
    title="Axon Tool-Calling Customer Support Agent API",
    description="Executes order lookups, return eligibility checks, and ticket creation against Neon PostgreSQL.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AgentRequest(BaseModel):
    message: str = Field(
        ..., min_length=2, examples=["Check order AX-1001 and open a return ticket."]
    )


class ToolTrace(BaseModel):
    tool: str
    args: dict


class AgentResponse(BaseModel):
    answer: str
    tools_called: list[ToolTrace]


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "Axon Support Agent API"}


@app.post("/agent", response_model=AgentResponse)
def agent_endpoint(payload: AgentRequest):
    try:
        return run_support_agent(payload.message)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
