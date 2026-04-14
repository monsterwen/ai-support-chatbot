"""Streamlit demo UI for the AI Customer Support Chatbot."""

import uuid

import httpx
import streamlit as st

API_BASE = "http://localhost:8000"

st.set_page_config(page_title="AI Support Chatbot", page_icon="💬", layout="wide")

# ------------------------------------------------------------------
# Session state
# ------------------------------------------------------------------
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]
if "messages" not in st.session_state:
    st.session_state.messages = []

# ------------------------------------------------------------------
# Sidebar: document upload & stats
# ------------------------------------------------------------------
with st.sidebar:
    st.header("📚 Knowledge Base")

    uploaded_file = st.file_uploader(
        "Upload a document (PDF or TXT)", type=["pdf", "txt"]
    )
    if uploaded_file and st.button("Add to Knowledge Base"):
        with st.spinner("Processing document..."):
            files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
            try:
                resp = httpx.post(f"{API_BASE}/upload", files=files, timeout=60)
                if resp.status_code == 200:
                    data = resp.json()
                    st.success(f"Added {data['chunks_added']} chunks from {data['filename']}")
                else:
                    st.error(f"Upload failed: {resp.json().get('detail', 'Unknown error')}")
            except httpx.ConnectError:
                st.error("Cannot connect to the API server. Is it running on port 8000?")

    st.divider()

    # Show stats
    try:
        stats = httpx.get(f"{API_BASE}/knowledge-base/stats", timeout=5).json()
        st.metric("Documents Chunks", stats["total_chunks"])
    except Exception:
        st.info("API server not connected.")

    st.divider()

    if st.button("🗑️ Clear Chat History"):
        st.session_state.messages = []
        httpx.delete(f"{API_BASE}/history/{st.session_state.session_id}", timeout=5)
        st.rerun()

# ------------------------------------------------------------------
# Main chat area
# ------------------------------------------------------------------
st.title("💬 AI Customer Support Chatbot")
st.caption("Ask questions about your uploaded documents.")

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("📎 Sources"):
                for src in msg["sources"]:
                    st.write(f"- **{src['source']}** (relevance: {src['score']:.2%})")

# Chat input
if prompt := st.chat_input("Type your question here..."):
    # Show user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Get AI response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                resp = httpx.post(
                    f"{API_BASE}/chat",
                    json={
                        "question": prompt,
                        "session_id": st.session_state.session_id,
                    },
                    timeout=30,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    st.markdown(data["answer"])
                    sources = data.get("sources", [])
                    if sources:
                        with st.expander("📎 Sources"):
                            for src in sources:
                                st.write(
                                    f"- **{src['source']}** (relevance: {src['score']:.2%})"
                                )
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": data["answer"],
                        "sources": sources,
                    })
                else:
                    err = resp.json().get("detail", "Unknown error")
                    st.error(f"Error: {err}")
            except httpx.ConnectError:
                st.error(
                    "Cannot connect to the API server. "
                    "Make sure it is running: `uvicorn app.main:app --reload`"
                )
