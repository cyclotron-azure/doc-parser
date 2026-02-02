# FastAPI Endpoint Quickstart

## Overview

The FastAPI app provides a simple HTTP endpoint to upload documents (PDF, TXT, MD) for triage classification.

## Starting the Server

```bash
# Install dependencies
uv sync

# Start the server
uv run uvicorn src.api:app --reload
```

Server will be available at `http://127.0.0.1:8000`

## API Endpoints

### Health Check

```bash
curl http://127.0.0.1:8000/health
```

Response: `{"status":"ok"}`

### File Upload & Triage

**Endpoint:** `POST /api/v1/triage/file`

**Request:**

```bash
curl -F "file=@path/to/document.pdf" http://127.0.0.1:8000/api/v1/triage/file
```

**Supported Formats:**

- `.pdf` - PDF documents (text-based or image-based)
- `.txt` - Plain text files
- `.md` - Markdown files

**Response:**

```json
{
  "document_id": "document",
  "classification_type": "CategoryA",
  "severity": "high",
  "category": "operational",
  "summary": "Description of the issue...",
  "suggested_department": "Maintenance",
  "next_action": "CreateDraft",
  "confidence": 0.94,
  "processing_time_ms": 2853.45,
  "citations": [
    {
      "source_file": "policy.txt",
      "page_number": null,
      "extracted_text": "Relevant excerpt...",
      "confidence": 0.92
    }
  ]
}
```

## Examples

### Upload a Text File

```bash
curl -F "file=@sample_docs/maintenance_report.txt" \
  http://127.0.0.1:8000/api/v1/triage/file | jq
```

### Upload a PDF

```bash
curl -F "file=@sample_docs/critical_alert.pdf" \
  http://127.0.0.1:8000/api/v1/triage/file | jq
```

### Upload an Image-Based PDF

```bash
curl -F "file=@sample_docs/scanned_form.pdf" \
  http://127.0.0.1:8000/api/v1/triage/file | jq
```

The API automatically detects:

- **Text-based PDFs**: Extracts and classifies text
- **Image-based PDFs**: Extracts images and uses multimodal classification
- **Plain text**: Chunks and classifies directly

## Response Status Codes

| Code | Meaning |
|------|---------|
| 200  | Success |
| 400  | Empty file upload |
| 413  | File exceeds size limit |
| 415  | Unsupported file format |
| 422  | No extractable content |
| 500  | Server error |
| 503  | Service not ready (startup in progress) |

## Configuration

The API respects all environment variables from `.env`:

```bash
# Required (from .env)
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key
AZURE_PROJECT_ENDPOINT=https://your-project.ai.azure.com

# Optional
MAX_DOCUMENT_SIZE_MB=50           # Default: 50
AGENT_MODEL=gpt-4o               # Default: gpt-4o
AGENT_TEMPERATURE=0.3            # Default: 0.3
LOG_LEVEL=INFO                   # Default: INFO
```

## Integration Example (Python)

```python
import httpx
import json

async with httpx.AsyncClient() as client:
    with open("document.pdf", "rb") as f:
        response = await client.post(
            "http://127.0.0.1:8000/api/v1/triage/file",
            files={"file": f}
        )
    
    result = response.json()
    print(f"Classification: {result['classification_type']}")
    print(f"Severity: {result['severity']}")
    print(f"Next Action: {result['next_action']}")
```

## Production Deployment

**Docker:**

```bash
docker build -t intake-api .
docker run -e AZURE_OPENAI_API_KEY=... -e AZURE_OPENAI_ENDPOINT=... -p 8000:8000 intake-api
```

**With Gunicorn:**

```bash
uvicorn src.api:app --host 0.0.0.0 --port 8000 --workers 4
```

## Troubleshooting

### "Service not ready"

The API is still initializing. Wait a few seconds and retry.

### "No text or images extracted"

- For PDFs: Ensure the file is not corrupted
- For images: Make sure images are in a supported format
- For text: Ensure the file has readable content

### Azure credential errors

```bash
# Verify .env is loaded at project root
ls -la .env

# Check Azure credentials
az account show
```

### Rate limiting (429 errors)

- Add delays between requests
- Reduce document size
- Process in batches with delays

## Next Steps

- See [README.md](README.md) for full documentation
- See [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md) for integration patterns
- Review [examples/](examples/) for sample workflows
