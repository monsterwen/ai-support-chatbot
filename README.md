# AI Customer Support Chatbot

> A RAG-powered chatbot that connects to your enterprise knowledge base and answers customer questions using Claude AI.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-0.3-1C3C3C?logo=langchain&logoColor=white)
![Anthropic](https://img.shields.io/badge/Claude_API-Anthropic-D97757?logo=anthropic&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_DB-FF6F00)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?logo=streamlit&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Architecture

```mermaid
flowchart LR
    User([fa:fa-user User])

    subgraph Frontend
        UI[Streamlit Web UI]
    end

    subgraph Backend ["Backend (FastAPI)"]
        API[REST API]
        LC[LangChain Orchestrator]
        KB[Knowledge Base Manager]
    end

    subgraph External
        Claude[Claude API\nAnthropic]
        Chroma[(ChromaDB\nVector Store)]
    end

    User -- question --> UI
    UI -- HTTP POST /chat --> API
    API --> LC

    LC -- retrieve context --> KB
    KB -- similarity search --> Chroma
    Chroma -- relevant chunks --> KB
    KB -- context --> LC

    LC -- prompt + context --> Claude
    Claude -- answer --> LC

    LC -- response --> API
    API -- JSON --> UI
    UI -- answer + sources --> User

    User -- upload docs --> UI
    UI -- HTTP POST /upload --> API
    API --> KB
    KB -- chunk & embed --> Chroma

    style User fill:#E3F2FD,stroke:#1565C0,color:#000
    style UI fill:#FCE4EC,stroke:#C62828,color:#000
    style API fill:#E8F5E9,stroke:#2E7D32,color:#000
    style LC fill:#E8F5E9,stroke:#2E7D32,color:#000
    style KB fill:#E8F5E9,stroke:#2E7D32,color:#000
    style Claude fill:#FFF3E0,stroke:#E65100,color:#000
    style Chroma fill:#F3E5F5,stroke:#6A1B9A,color:#000
```

**How it works:**

1. **Upload** documents (PDF/TXT) which are chunked and stored in ChromaDB.
2. **Ask a question** through the UI or API.
3. The system retrieves the most relevant document chunks via similarity search.
4. LangChain sends the question + context to the Claude API.
5. Claude generates a grounded answer citing the source documents.

---

## Features

- **RAG Pipeline** - Retrieval-Augmented Generation ensures answers are grounded in your actual documents
- **Document Upload** - Ingest PDF and TXT files into the vector knowledge base
- **Conversation History** - Multi-session support with persistent chat history
- **REST API** - Clean FastAPI endpoints with automatic OpenAPI/Swagger docs
- **Web UI** - Streamlit-based demo interface with real-time chat
- **Source Citations** - Every answer includes relevance-scored source references
- **Configurable** - Model, chunking, and server settings via environment variables

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| LLM | Claude API (Anthropic) | Natural language understanding and generation |
| Orchestration | LangChain | Prompt management, RAG pipeline |
| Vector DB | ChromaDB | Document embedding storage and similarity search |
| Backend | FastAPI | REST API with async support |
| Frontend | Streamlit | Interactive demo web UI |
| Document Processing | PyPDF, LangChain TextSplitter | PDF/TXT parsing and chunking |

---

## Quick Start

### Prerequisites

- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/ai-support-chatbot.git
cd ai-support-chatbot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### Run the API Server

```bash
uvicorn app.main:app --reload
```

The API is now available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

### Run the Streamlit UI

```bash
# In a separate terminal
streamlit run ui/streamlit_app.py
```

The UI opens at `http://localhost:8501`.

### Load Sample Documents

Upload the included sample docs through the UI, or via curl:

```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@data/sample_docs/product_faq.txt"
```

---

## API Documentation

### `POST /chat`

Send a question and get an AI-generated answer.

**Request:**
```json
{
  "question": "What are the pricing plans?",
  "session_id": "user-123",
  "top_k": 3
}
```

**Response:**
```json
{
  "answer": "Acme CloudSync offers three plans: Starter at $9/user/month...",
  "sources": [
    { "source": "product_faq.txt", "score": 0.89 }
  ],
  "session_id": "user-123"
}
```

### `POST /upload`

Upload a document to the knowledge base.

```bash
curl -X POST http://localhost:8000/upload -F "file=@document.pdf"
```

### `GET /history/{session_id}`

Retrieve conversation history for a session.

### `DELETE /history/{session_id}`

Clear conversation history for a session.

### `GET /knowledge-base/stats`

Get knowledge base statistics (total chunks, collection name).

### `DELETE /knowledge-base`

Clear all documents from the knowledge base.

> Full interactive API docs available at `/docs` when the server is running.

---

## Screenshots

<!-- Add screenshots of your running application here -->

| Chat Interface | Document Upload |
|:-:|:-:|
| ![Chat Demo](docs/screenshots/chat_demo.png) | ![Upload Demo](docs/screenshots/upload_demo.png) |

> *Screenshots are placeholders. Run the app and capture your own!*

---

## Use Cases

### 1. SaaS Product Support
Connect your product documentation, FAQ, and troubleshooting guides. Customers get instant, accurate answers without waiting for a human agent.

### 2. Internal IT Helpdesk
Upload IT policies, onboarding guides, and system documentation. Employees can self-serve common IT questions 24/7.

### 3. E-commerce Customer Service
Ingest return policies, shipping info, and product catalogs. Handle routine inquiries automatically and escalate complex cases to human agents.

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Project Structure

```
ai-support-chatbot/
├── app/
│   ├── main.py              # FastAPI application & endpoints
│   ├── chatbot.py           # RAG chatbot logic & conversation history
│   ├── knowledge_base.py    # Document ingestion & vector search
│   └── config.py            # Environment-based configuration
├── ui/
│   └── streamlit_app.py     # Streamlit demo interface
├── data/
│   └── sample_docs/         # Example documents for testing
├── tests/
│   └── test_chatbot.py      # Unit tests
├── requirements.txt
├── .env.example
└── README.md
```

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

<p align="center">
  Built with Claude API by Anthropic
</p>
