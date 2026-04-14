"""Tests for knowledge base and chatbot components."""

import tempfile
from pathlib import Path

import pytest

from app.knowledge_base import KnowledgeBase


@pytest.fixture()
def kb(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> KnowledgeBase:
    """Create a KnowledgeBase backed by a temporary directory."""
    monkeypatch.setattr("app.config.settings.CHROMA_PERSIST_DIR", str(tmp_path / "chroma"))
    monkeypatch.setattr("app.config.settings.COLLECTION_NAME", "test_collection")
    return KnowledgeBase()


@pytest.fixture()
def sample_txt(tmp_path: Path) -> str:
    """Write a small sample TXT file and return its path."""
    content = (
        "Acme CloudSync supports file sharing and real-time collaboration.\n"
        "The Business plan costs $19 per user per month and includes 1TB storage.\n"
        "All data is encrypted using AES-256 at rest and TLS 1.3 in transit.\n"
    )
    p = tmp_path / "sample.txt"
    p.write_text(content)
    return str(p)


class TestKnowledgeBase:
    """Unit tests for the KnowledgeBase class."""

    def test_add_document_txt(self, kb: KnowledgeBase, sample_txt: str) -> None:
        count = kb.add_document(sample_txt, source_name="test.txt")
        assert count > 0
        stats = kb.get_stats()
        assert stats["total_chunks"] == count

    def test_search_returns_results(self, kb: KnowledgeBase, sample_txt: str) -> None:
        kb.add_document(sample_txt)
        results = kb.search("How much does the Business plan cost?")
        assert len(results) > 0
        assert "content" in results[0]
        assert "score" in results[0]

    def test_search_empty_kb(self, kb: KnowledgeBase) -> None:
        results = kb.search("anything")
        assert results == []

    def test_clear(self, kb: KnowledgeBase, sample_txt: str) -> None:
        kb.add_document(sample_txt)
        assert kb.get_stats()["total_chunks"] > 0
        kb.clear()
        assert kb.get_stats()["total_chunks"] == 0

    def test_unsupported_file_type(self, kb: KnowledgeBase, tmp_path: Path) -> None:
        p = tmp_path / "data.csv"
        p.write_text("a,b,c")
        with pytest.raises(ValueError, match="Unsupported file type"):
            kb.add_document(str(p))

    def test_file_not_found(self, kb: KnowledgeBase) -> None:
        with pytest.raises(FileNotFoundError):
            kb.add_document("/nonexistent/path.txt")


class TestChatbotHistory:
    """Tests for chatbot conversation history (no LLM calls)."""

    def test_history_isolation(self) -> None:
        from app.chatbot import Chatbot

        # We can test history logic without calling the LLM
        bot = Chatbot.__new__(Chatbot)
        bot._history = {}

        bot._append_history("s1", "q1", "a1")
        bot._append_history("s2", "q2", "a2")

        assert len(bot.get_history("s1")) == 1
        assert len(bot.get_history("s2")) == 1
        assert bot.get_history("s1")[0]["question"] == "q1"

    def test_clear_history(self) -> None:
        from app.chatbot import Chatbot

        bot = Chatbot.__new__(Chatbot)
        bot._history = {}

        bot._append_history("s1", "q", "a")
        bot.clear_history("s1")
        assert bot.get_history("s1") == []
