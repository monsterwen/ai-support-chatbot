# AI Customer Support Chatbot

> A RAG-powered chatbot that connects to your enterprise knowledge base and answers customer questions. Supports international (Claude) and China (Zhipu GLM, DeepSeek, Moonshot, Qwen) LLM providers with Lark and WeChat Work integrations.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-0.3-1C3C3C?logo=langchain&logoColor=white)
![Anthropic](https://img.shields.io/badge/Claude-Anthropic-D97757?logo=anthropic&logoColor=white)
![DeepSeek](https://img.shields.io/badge/DeepSeek-China-4D6BFF)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_DB-FF6F00)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?logo=streamlit&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Architecture

```mermaid
flowchart TB
    subgraph Channels ["User Channels"]
        Web([Streamlit Web UI])
        Lark([Lark / Feishu Bot])
        WeChat([WeChat Work Bot])
    end

    subgraph Backend ["Backend (FastAPI)"]
        API[REST API\n+ Webhooks]
        LC[LangChain\nOrchestrator]
        KB[Knowledge Base\nManager]
    end

    subgraph LLMs ["LLM Providers (configurable)"]
        Claude[Claude API\nAnthropic]
        Zhipu[Zhipu GLM\n智谱AI]
        DS[DeepSeek]
        Moon[Moonshot\nKimi]
        Qwen[Tongyi Qwen\n通义千问]
    end

    Chroma[(ChromaDB\nVector Store)]

    Web -- "HTTP /chat" --> API
    Lark -- "POST /webhook/lark" --> API
    WeChat -- "POST /webhook/wechat" --> API

    API --> LC
    LC -- "retrieve context" --> KB
    KB -- "similarity search" --> Chroma
    Chroma -- "relevant chunks" --> KB
    KB -- "context" --> LC

    LC -. "prompt + context" .-> Claude
    LC -. "prompt + context" .-> Zhipu
    LC -. "prompt + context" .-> DS
    LC -. "prompt + context" .-> Moon
    LC -. "prompt + context" .-> Qwen

    Claude -. answer .-> LC
    Zhipu -. answer .-> LC
    DS -. answer .-> LC
    Moon -. answer .-> LC
    Qwen -. answer .-> LC

    LC -- response --> API
    API -- answer --> Web
    API -- reply --> Lark
    API -- reply --> WeChat

    style Web fill:#FCE4EC,stroke:#C62828,color:#000
    style Lark fill:#E3F2FD,stroke:#1565C0,color:#000
    style WeChat fill:#E8F5E9,stroke:#2E7D32,color:#000
    style API fill:#F5F5F5,stroke:#616161,color:#000
    style LC fill:#F5F5F5,stroke:#616161,color:#000
    style KB fill:#F5F5F5,stroke:#616161,color:#000
    style Claude fill:#FFF3E0,stroke:#E65100,color:#000
    style Zhipu fill:#FFF3E0,stroke:#E65100,color:#000
    style DS fill:#FFF3E0,stroke:#E65100,color:#000
    style Moon fill:#FFF3E0,stroke:#E65100,color:#000
    style Qwen fill:#FFF3E0,stroke:#E65100,color:#000
    style Chroma fill:#F3E5F5,stroke:#6A1B9A,color:#000
```

**How it works:**

1. Users interact via **Streamlit UI**, **Lark bot**, or **WeChat Work bot**.
2. Questions hit the FastAPI backend through REST or webhook endpoints.
3. The system retrieves the most relevant document chunks from ChromaDB.
4. LangChain sends the question + context to the configured LLM provider.
5. The LLM generates a grounded answer citing the source documents.

---

## Features

- **RAG Pipeline** - Retrieval-Augmented Generation ensures answers are grounded in your actual documents
- **Multi-LLM Support** - Switch between Claude, Zhipu GLM, DeepSeek, Moonshot Kimi, and Alibaba Qwen via config
- **Lark / Feishu Integration** - Deploy as a Lark bot for enterprise teams in China
- **WeChat Work Integration** - Connect to WeChat Work for customer-facing support
- **Document Upload** - Ingest PDF and TXT files into the vector knowledge base
- **Conversation History** - Multi-session support with persistent chat history per channel
- **REST API** - Clean FastAPI endpoints with automatic OpenAPI/Swagger docs
- **Web UI** - Streamlit-based demo interface with real-time chat
- **Source Citations** - Every answer includes relevance-scored source references

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| LLM (International) | Claude API (Anthropic) | Default LLM provider |
| LLM (China) | Zhipu GLM, DeepSeek, Moonshot, Qwen | China-accessible alternatives |
| Orchestration | LangChain | Prompt management, multi-provider RAG pipeline |
| Vector DB | ChromaDB | Document embedding storage and similarity search |
| Backend | FastAPI | REST API + webhook endpoints |
| Frontend | Streamlit | Interactive demo web UI |
| Messaging (China) | Lark / Feishu, WeChat Work | Enterprise chat integrations |

---

## Quick Start

### Prerequisites

- Python 3.10+
- An API key for your chosen LLM provider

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

# For China LLM providers, also install:
# pip install zhipuai    # for Zhipu GLM
# pip install dashscope  # for Alibaba Qwen

# Configure environment
cp .env.example .env
# Edit .env — set LLM_PROVIDER and the corresponding API key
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

## China Deployment Guide

### Step 1: Choose an LLM Provider

| Provider | Model | Strength | Sign Up |
|----------|-------|----------|---------|
| Zhipu AI | GLM-4 | Best Chinese language understanding | open.bigmodel.cn |
| DeepSeek | deepseek-chat | Strong reasoning, cost-effective | platform.deepseek.com |
| Moonshot | moonshot-v1-8k | Fast, good for conversations | platform.moonshot.cn |
| Alibaba Qwen | qwen-plus | Large context, enterprise features | dashscope.aliyun.com |

Set in `.env`:
```bash
LLM_PROVIDER=deepseek          # or zhipu, moonshot, qwen
DEEPSEEK_API_KEY=your-key-here
```

### Step 2: Set Up Lark Bot (Optional)

1. Go to [Feishu Open Platform](https://open.feishu.cn/) and create an app
2. Enable **Bot** capability
3. Subscribe to `im.message.receive_v1` event
4. Set webhook URL: `https://your-domain/webhook/lark`
5. Add credentials to `.env`:
   ```bash
   LARK_APP_ID=cli_xxxxx
   LARK_APP_SECRET=xxxxx
   LARK_VERIFICATION_TOKEN=xxxxx
   ```

### Step 3: Set Up WeChat Work Bot (Optional)

1. Go to [WeChat Work Admin](https://work.weixin.qq.com/) and create an app
2. Enable **Receive Messages** API
3. Set callback URL: `https://your-domain/webhook/wechat`
4. Add credentials to `.env`:
   ```bash
   WECHAT_CORP_ID=ww_xxxxx
   WECHAT_CORP_SECRET=xxxxx
   WECHAT_AGENT_ID=1000002
   WECHAT_TOKEN=xxxxx
   WECHAT_ENCODING_AES_KEY=xxxxx
   ```

### Step 4: Deploy

For China hosting, consider: Alibaba Cloud (aliyun), Tencent Cloud, or Huawei Cloud.

```bash
# Example: run with gunicorn for production
pip install gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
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

### `POST /webhook/lark`

Lark / Feishu event callback endpoint. Handles `url_verification` and message events.

### `POST /webhook/wechat`

WeChat Work message callback endpoint. Returns `"success"` per WeChat spec.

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

### 2. Internal IT Helpdesk (via Lark)
Deploy as a Lark bot for your engineering team. Upload IT policies, onboarding guides, and system documentation. Employees ask questions directly in Lark.

### 3. E-commerce Customer Service (via WeChat Work)
Connect to WeChat Work for customer-facing support. Ingest return policies, shipping info, and product catalogs. Handle routine inquiries automatically.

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
│   ├── main.py              # FastAPI app, REST + webhook endpoints
│   ├── chatbot.py           # Multi-LLM RAG chatbot logic
│   ├── knowledge_base.py    # Document ingestion & vector search
│   ├── config.py            # Environment-based configuration
│   └── integrations/
│       ├── lark_bot.py      # Lark / Feishu bot integration
│       └── wechat_bot.py    # WeChat Work bot integration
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
  Built with Claude API by Anthropic &bull; China-ready with Lark & WeChat Work
</p>
