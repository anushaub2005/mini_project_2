# DocuMind AI — Retrieval-Augmented Document Intelligence Assistant

A full-stack **Retrieval-Augmented Generation (RAG)** web application that lets users upload PDF, DOCX, and TXT documents, index their contents into a semantic vector database, and ask grounded questions with page-level source citations.

## Features

- **Document Management**: Drag-and-drop multi-file upload (PDF, DOCX, TXT) with file size/type validation, duplicate detection (SHA-256), processing progress, and deletion (removes both SQLite records and FAISS vectors).
- **Document Processing Pipeline**: Page-aware text extraction (`pypdf`, `python-docx`, Python file handling), overlapping text chunking with page metadata, and dense vector embeddings using `sentence-transformers/all-MiniLM-L6-v2`.
- **Vector Search & Grounded RAG**: Persistent `FAISS` (`IndexIDMap2` + inner-product cosine similarity) top-k retrieval paired with Google **Gemini** (`gemini-2.5-flash`) for strictly grounded answers and `"I could not find this information in your uploaded documents."` fallback.
- **AI Chat Assistant**: ChatGPT-style interface with conversational follow-up context, expandable source citations (document name, page number, relevance score, text snippet), persistent SQLite chat history, and Clear Chat.
- **Dashboard & Analytics**: Live KPIs, recent uploads and chat activity, document processing breakdown, format distribution, and most frequently queried documents.

## Technology Stack

- **Frontend**: React.js, Vite, Tailwind CSS, Lucide React
- **Backend**: Python 3.11+, FastAPI, Uvicorn, Pydantic Settings
- **AI / RAG**: Sentence Transformers (`all-MiniLM-L6-v2`), FAISS (`faiss-cpu`), Google GenAI SDK (`google-genai`)
- **Document Parsing**: `pypdf`, `python-docx`
- **Database**: SQLite (`documents`, `document_chunks`, `chat_history`)

## Project Structure

```text
rag-document-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database/db.py
│   │   ├── models/schemas.py
│   │   ├── rag/
│   │   │   ├── embeddings.py
│   │   │   ├── vector_store.py
│   │   │   └── llm.py
│   │   ├── routes/
│   │   │   ├── documents.py
│   │   │   ├── chat.py
│   │   │   └── analytics.py
│   │   ├── services/
│   │   │   ├── document_processor.py
│   │   │   ├── document_service.py
│   │   │   ├── rag_service.py
│   │   │   └── analytics_service.py
│   │   └── utils/file_utils.py
│   ├── tests/test_api.py
│   ├── uploads/
│   ├── vector_store/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/client.js
│   │   ├── components/
│   │   ├── pages/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
└── README.md
```

## Installation & Setup

### 1. Configure Environment Variables

Create `backend/.env` from `backend/.env.example`:

```bash
cd rag-document-assistant/backend
cp .env.example .env
```

Edit `backend/.env` and set your Gemini API key (get one from [Google AI Studio](https://aistudio.google.com/apikey)):

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
```

> **Note**: Document upload, text extraction, embedding generation, and FAISS indexing work out of the box, while `/api/chat/ask` requires a valid `GEMINI_API_KEY`.

### 2. Backend Setup

```bash
cd rag-document-assistant/backend
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
cd rag-document-assistant/frontend
npm install
```

## Running the Application

### Start the FastAPI Backend

```bash
cd rag-document-assistant/backend
.\venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

- API Base URL: `http://127.0.0.1:8000`
- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`

### Start the React Frontend

In a separate terminal:

```bash
cd rag-document-assistant/frontend
npm run dev
```

- Frontend URL: `http://localhost:5173`

## Running Backend Tests

```bash
cd rag-document-assistant/backend
.\venv\Scripts\python.exe -m unittest tests\test_api.py -v
```

## How to Use

1. Open `http://localhost:5173` in your browser.
2. Navigate to **Documents** and drag-and-drop one or more `.pdf`, `.docx`, or `.txt` files.
3. Wait for processing to complete (status changes to **Processed** with page & chunk counts).
4. Open **AI Assistant**, ask a question about your documents, and inspect the cited document names and page numbers.
5. View **Dashboard** and **Analytics** for live metrics and most-queried document insights.
