# Document Analysis Chatbot Backend

FastAPI backend for the document analysis chatbot using LangExtract and Gemini.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your Gemini API key
```

3. Run the server:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

## API Documentation

- Interactive docs: `http://localhost:8000/docs`
- OpenAPI spec: `http://localhost:8000/openapi.json`

## Endpoints

- `POST /upload` - Upload documents for analysis
- `POST /chat` - Send chat messages and get responses
- `GET /documents` - List uploaded documents
- `DELETE /documents/{id}` - Delete a document
- `GET /health` - Health check