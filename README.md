# Mini Pluggable AI Chat Proxy

A lightweight FastAPI service that routes chat requests to different providers with Server-Sent Events (SSE) support.

## Features

- **Multiple Providers**: Support for different AI providers (Mock and Echo)
- **Streaming Support**: Real-time token streaming using SSE
- **Simple API**: Clean and easy-to-use endpoints
- **Type Safety**: Built with Pydantic for request/response validation

## Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Server

```bash
uvicorn main:app --reload
```

The server will start at `http://localhost:8000`

## API Documentation

Once the server is running, you can access the interactive API documentation at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

### POST /v1/chat

Send a chat message to the AI service.

**Request Body:**
```json
{
  "org_id": "org_123",
  "message": "Your message here",
  "config": {
    "provider": "mock",
    "model": "gpt-3.5-like",
    "stream": true
  }
}
```

**Parameters:**
- `provider`: The AI provider to use (`mock` or `echo`)
- `model`: The model to use (default: "gpt-3.5-like")
- `stream`: Whether to use streaming response (default: `true`)

**Responses:**
- If `stream: false`: Returns a JSON response with the complete message
- If `stream: true`: Returns an SSE stream of message chunks

### GET /health

Check if the service is running.

**Response:**
```json
{
  "status": "ok"
}
```

## Providers

### 1. Mock Provider
- **Provider Name**: `mock`
- **Description**: Simulates an AI response with multiple chunks and delays
- **Streaming**: Supports both streaming and non-streaming responses

### 2. Echo Provider
- **Provider Name**: `echo`
- **Description**: Returns the input message in UPPERCASE
- **Streaming**: Supports both streaming and non-streaming responses

## Example Usage

### Using cURL

**Non-streaming Request:**
```bash
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "org_id": "org_123",
    "message": "Hello, world!",
    "config": {"stream": false}
  }'
```

**Streaming Request:**
```bash
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "org_id": "org_123",
    "message": "Hello, world!",
    "config": {"stream": true}
  }'
```

### Using Python

```python
import httpx
import json

# Non-streaming
response = httpx.post(
    "http://localhost:8000/v1/chat",
    json={
        "org_id": "org_123",
        "message": "Hello, world!",
        "config": {"stream": False}
    }
)
print(response.json())

# Streaming
with httpx.stream(
    "POST",
    "http://localhost:8000/v1/chat",
    json={
        "org_id": "org_123",
        "message": "Hello, world!",
        "config": {"stream": True}
    }
) as response:
    for line in response.iter_lines():
        if line.startswith("data:"):
            print(json.loads(line[5:]))
```

## Error Handling

The API returns appropriate HTTP status codes and error messages in case of failures:

- `400 Bad Request`: Invalid request parameters
- `500 Internal Server Error`: Server-side error

## License

MIT
