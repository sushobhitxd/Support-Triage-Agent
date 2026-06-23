"""
Tests for the RAG pipeline — chunking and document loading.
"""

import pytest
from src.rag.pipeline import chunk_document, load_documents


class TestChunking:
    """Tests for document chunking logic."""

    def test_small_document_single_chunk(self):
        content = "# FAQ\n\nHow do I reset my password?\nGo to settings and click reset."
        chunks = chunk_document(content, source="faq.md", chunk_size=500)
        assert len(chunks) == 1
        assert chunks[0]["source"] == "faq.md"

    def test_large_document_multiple_chunks(self):
        # Create a document that's clearly larger than chunk_size
        sections = []
        for i in range(10):
            sections.append(f"## Section {i}\n\n{'Lorem ipsum dolor sit amet. ' * 20}")
        content = "\n\n".join(sections)

        chunks = chunk_document(content, source="big_doc.md", chunk_size=200)
        assert len(chunks) > 1

    def test_chunks_have_correct_metadata(self):
        content = "# Title\n\nSome content here."
        chunks = chunk_document(content, source="test.md")
        for chunk in chunks:
            assert "text" in chunk
            assert "source" in chunk
            assert "chunk_index" in chunk
            assert chunk["source"] == "test.md"

    def test_chunk_indices_are_sequential(self):
        content = "\n\n".join([f"## Section {i}\n\n{'Text ' * 100}" for i in range(5)])
        chunks = chunk_document(content, source="test.md", chunk_size=200)
        indices = [c["chunk_index"] for c in chunks]
        assert indices == list(range(len(indices)))

    def test_empty_document(self):
        chunks = chunk_document("", source="empty.md")
        assert len(chunks) == 0
