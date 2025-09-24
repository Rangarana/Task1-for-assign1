import asyncio
import uuid
from typing import AsyncIterator, Union

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sse_starlette.sse import EventSourceResponse

# Initialize FastAPI app
app = FastAPI(title="Mini Pluggable AI Chat Proxy")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Models
class ChatConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str = "mock"
    model: str = "gpt-3.5-like"
    stream: bool = True

class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    org_id: str
    message: str
    config: ChatConfig = Field(default_factory=ChatConfig)

class ChatResponseData(BaseModel):
    message: str

class MetaData(BaseModel):
    provider: str
    model: str

class ChatResponse(BaseModel):
    ok: bool = True
    data: ChatResponseData
    meta: MetaData
    trace_id: str

# Provider Interface
class BaseProvider:
    def __init__(self, model: str):
        self.model = model

    async def generate(self, message: str, *, stream: bool = True) -> AsyncIterator[str]:
        raise NotImplementedError

# Mock Provider
class MockProvider(BaseProvider):
    async def generate(self, message: str, *, stream: bool = True) -> AsyncIterator[str]:
        chunks = [
            f"Processing your request about '{message[:20]}...'\n\n",
            "Here is a response generated in chunks. ",
            "Each chunk is streamed separately. ",
            "This simulates how an LLM would stream tokens. ",
            f"Model used: {self.model}. ",
            "\n\n[End of response]"
        ]
        
        if stream:
            for chunk in chunks:
                await asyncio.sleep(0.1)  # Simulate processing delay
                yield chunk
        else:
            # Non-streaming mode: yield a single combined message
            yield "".join(chunks)

# Echo Provider
class EchoProvider(BaseProvider):
    async def generate(self, message: str, *, stream: bool = True) -> AsyncIterator[str]:
        response = f"ECHO: {message.upper()}"
        
        if stream:
            # Split into chunks of 5 characters for streaming
            chunk_size = 5
            for i in range(0, len(response), chunk_size):
                await asyncio.sleep(0.05)  # Small delay between chunks
                yield response[i:i + chunk_size]
        else:
            # Non-streaming mode: yield the full response once
            yield response

# Provider Registry
PROVIDERS = {
    "mock": MockProvider,
    "echo": EchoProvider,
}

def get_provider(provider_name: str, model: str) -> BaseProvider:
    provider_class = PROVIDERS.get(provider_name.lower())
    if not provider_class:
        raise HTTPException(status_code=400, detail=f"Provider '{provider_name}' not found")
    return provider_class(model)

# Helper function to create response
def create_response(
    message: str,
    provider: str,
    model: str,
    trace_id: str,
    status_code: int = 200
) -> ChatResponse:
    return ChatResponse(
        ok=True,
        data=ChatResponseData(message=message),
        meta=MetaData(provider=provider, model=model),
        trace_id=trace_id
    )

# SSE Event Generator
async def generate_events(message: str, provider: BaseProvider, config: ChatConfig):
    try:
        async for chunk in provider.generate(message, stream=config.stream):
            yield {
                "event": "message",
                "data": chunk
            }
    except Exception as e:
        yield {
            "event": "error",
            "data": str(e)
        }

# API Endpoints
@app.post("/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    trace_id = str(uuid.uuid4())
    config = request.config
    
    try:
        provider = get_provider(config.provider, config.model)
        
        if not config.stream:
            # Non-streaming response
            # Collect all chunks into a single message
            chunks: list[str] = []
            async for chunk in provider.generate(request.message, stream=False):
                chunks.append(chunk)
            response = "".join(chunks)
            return create_response(
                message=response,
                provider=config.provider,
                model=config.model,
                trace_id=trace_id
            )
        else:
            # Streaming response with SSE
            provider = get_provider(config.provider, config.model)
            return EventSourceResponse(
                generate_events(request.message, provider, config),
                media_type="text/event-stream"
            )
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "ok"}

# Run with: uvicorn main:app --reload
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
