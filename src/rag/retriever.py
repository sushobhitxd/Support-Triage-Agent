"""
RAG Retriever — queries ChromaDB for relevant document chunks at runtime.

Separated from pipeline.py because ingestion is a one-time batch operation,
while retrieval happens on every ticket and needs to be fast.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import chromadb
from .pipeline import get_chroma_client


@dataclass
class RetrievedChunk:
    """A single retrieved document chunk with its metadata."""
    text: str
    source: str           # e.g. "faq.md", "policies.md"
    product_id: str
    relevance_score: float  # Lower distance = more relevant (ChromaDB uses L2 distance)

    def __str__(self) -> str:
        return f"[{self.source}] (score: {self.relevance_score:.3f})\n{self.text}"


class Retriever:
    """
    Queries ChromaDB to find document chunks relevant to a customer's question.

    Usage:
        retriever = Retriever()
        chunks = retriever.query("How do I get a refund?", product_id="cloudsync_pro", top_k=5)
        context = retriever.format_context(chunks)
    """

    def __init__(self, db_path: str | None = None):
        self._client = get_chroma_client(db_path)

    def query(
        self,
        question: str,
        product_id: str,
        top_k: int = 5,
    ) -> list[RetrievedChunk]:
        """
        Retrieve the most relevant document chunks for a question.

        Args:
            question: The customer's question or issue description.
            product_id: Which product's docs to search (collection name).
            top_k: Number of chunks to return.

        Returns:
            List of RetrievedChunk objects, sorted by relevance.
        """
        try:
            collection = self._client.get_collection(name=product_id)
        except Exception:
            # Collection doesn't exist — docs haven't been ingested yet
            return []

        results = collection.query(
            query_texts=[question],
            n_results=min(top_k, collection.count()),
        )

        chunks = []
        if results and results["documents"] and results["documents"][0]:
            for i, doc_text in enumerate(results["documents"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else 0.0

                chunks.append(RetrievedChunk(
                    text=doc_text,
                    source=metadata.get("source", "unknown"),
                    product_id=metadata.get("product_id", product_id),
                    relevance_score=round(distance, 4),
                ))

        return chunks

    def format_context(self, chunks: list[RetrievedChunk]) -> str:
        """
        Format retrieved chunks into a single context string for LLM injection.

        Groups chunks by source file for readability.
        """
        if not chunks:
            return "No relevant documentation found."

        sections = []
        for i, chunk in enumerate(chunks, 1):
            sections.append(
                f"--- Document {i} (from {chunk.source}) ---\n"
                f"{chunk.text}\n"
            )

        return "\n".join(sections)
