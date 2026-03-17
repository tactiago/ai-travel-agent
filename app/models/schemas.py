from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Unique session identifier")
    message: str = Field(..., min_length=1, description="User message")


class ChatResponse(BaseModel):
    session_id: str
    message: str
    agent_used: str


class StreamEvent(BaseModel):
    event: str = "message"
    data: str = ""
    agent: str = ""


class HealthResponse(BaseModel):
    status: str
    redis: str
    postgres: str
