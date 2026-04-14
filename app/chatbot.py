"""Core chatbot logic: RAG pipeline with conversation history."""

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.config import settings
from app.knowledge_base import KnowledgeBase

SYSTEM_PROMPT = """You are a helpful customer support assistant. Answer the user's
question based ONLY on the provided context from the knowledge base. If the context
does not contain enough information to answer, say so honestly and suggest the user
contact a human agent.

Rules:
- Be concise and professional.
- Cite the source document when possible.
- Never make up information that is not in the context.
- If the question is unrelated to the available context, politely redirect."""


class Chatbot:
    """RAG-based chatbot that retrieves context and generates answers."""

    def __init__(self, knowledge_base: KnowledgeBase) -> None:
        self._kb = knowledge_base
        self._llm = ChatAnthropic(
            model=settings.MODEL_NAME,
            api_key=settings.ANTHROPIC_API_KEY,
            max_tokens=settings.MAX_TOKENS,
            temperature=settings.TEMPERATURE,
        )
        # session_id -> list of message dicts
        self._history: dict[str, list[dict]] = {}

    def chat(
        self,
        question: str,
        session_id: str = "default",
        top_k: int = 3,
    ) -> dict:
        """Process a user question and return an answer with sources.

        Returns:
            dict with keys: answer, sources, session_id
        """
        # 1. Retrieve relevant context
        hits = self._kb.search(question, top_k=top_k)
        context = self._build_context(hits)

        # 2. Build message list
        messages = self._build_messages(question, context, session_id)

        # 3. Generate response
        response = self._llm.invoke(messages)
        answer = response.content

        # 4. Update history
        self._append_history(session_id, question, answer)

        return {
            "answer": answer,
            "sources": [{"source": h["source"], "score": h["score"]} for h in hits],
            "session_id": session_id,
        }

    def get_history(self, session_id: str = "default") -> list[dict]:
        """Return the conversation history for a session."""
        return self._history.get(session_id, [])

    def clear_history(self, session_id: str = "default") -> None:
        """Clear conversation history for a session."""
        self._history.pop(session_id, None)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _build_context(hits: list[dict]) -> str:
        if not hits:
            return "No relevant context found in the knowledge base."
        parts: list[str] = []
        for i, hit in enumerate(hits, 1):
            parts.append(f"[Source {i}: {hit['source']}]\n{hit['content']}")
        return "\n\n---\n\n".join(parts)

    def _build_messages(
        self, question: str, context: str, session_id: str
    ) -> list:
        messages = [SystemMessage(content=SYSTEM_PROMPT)]

        # Add conversation history
        for turn in self._history.get(session_id, [])[-6:]:  # last 6 turns
            messages.append(HumanMessage(content=turn["question"]))
            messages.append(AIMessage(content=turn["answer"]))

        # Current question with context
        user_msg = f"Context:\n{context}\n\nQuestion: {question}"
        messages.append(HumanMessage(content=user_msg))
        return messages

    def _append_history(
        self, session_id: str, question: str, answer: str
    ) -> None:
        if session_id not in self._history:
            self._history[session_id] = []
        self._history[session_id].append({
            "question": question,
            "answer": answer,
        })
