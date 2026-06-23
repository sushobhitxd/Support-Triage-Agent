"""
RAG Pipeline — document loading, chunking, and embedding into ChromaDB.

Run this module directly to ingest documents:
    python -m src.rag.pipeline

At runtime, use the Retriever class from retriever.py to query.
"""

from __future__ import annotations

import os
import re
import yaml
from pathlib import Path

import chromadb
from chromadb.config import Settings


def _load_settings() -> dict:
    """Load RAG settings from config/settings.yaml."""
    config_path = Path(__file__).parent.parent.parent / "config" / "settings.yaml"
    if config_path.exists():
        with open(config_path) as f:
            return yaml.safe_load(f).get("rag", {})
    return {}


def _load_products() -> dict:
    """Load product definitions from config/products.yaml."""
    config_path = Path(__file__).parent.parent.parent / "config" / "products.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f).get("products", {})


# ── Document Loading ──

def load_documents(corpus_path: str) -> list[dict]:
    """
    Read all markdown files from a corpus directory.

    Returns a list of dicts with 'content', 'source' (filename), and 'path'.
    """
    docs = []
    corpus_dir = Path(corpus_path)
    if not corpus_dir.exists():
        raise FileNotFoundError(f"Corpus directory not found: {corpus_path}")

    for md_file in sorted(corpus_dir.glob("*.md")):
        content = md_file.read_text(encoding="utf-8")
        docs.append({
            "content": content,
            "source": md_file.name,
            "path": str(md_file),
        })

    return docs


# ── Chunking ──

def chunk_document(
    content: str,
    source: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> list[dict]:
    """
    Split a document into overlapping chunks, respecting section boundaries.

    Strategy:
    1. First, split on markdown headings (## or ###)
    2. If a section is still too long, split on paragraph boundaries
    3. If a paragraph is still too long, split on sentences

    This preserves semantic coherence better than naive character splitting.

    Args:
        content: Full document text.
        source: Source filename (for metadata).
        chunk_size: Target chunk size in characters (not tokens, for simplicity).
        chunk_overlap: Character overlap between chunks.

    Returns:
        List of chunk dicts with 'text', 'source', and 'chunk_index'.
    """
    # Split on markdown headings (keep the heading with its content)
    sections = re.split(r"(?=^#{1,3}\s)", content, flags=re.MULTILINE)
    sections = [s.strip() for s in sections if s.strip()]

    chunks = []
    chunk_index = 0

    for section in sections:
        if len(section) <= chunk_size:
            chunks.append({
                "text": section,
                "source": source,
                "chunk_index": chunk_index,
            })
            chunk_index += 1
        else:
            # Split long sections into paragraphs
            paragraphs = section.split("\n\n")
            current_chunk = ""

            for para in paragraphs:
                if len(current_chunk) + len(para) + 2 <= chunk_size:
                    current_chunk = (current_chunk + "\n\n" + para).strip()
                else:
                    if current_chunk:
                        chunks.append({
                            "text": current_chunk,
                            "source": source,
                            "chunk_index": chunk_index,
                        })
                        chunk_index += 1
                        # Keep overlap from end of previous chunk
                        overlap_text = current_chunk[-chunk_overlap:] if chunk_overlap > 0 else ""
                        current_chunk = overlap_text + "\n\n" + para
                    else:
                        current_chunk = para

            if current_chunk.strip():
                chunks.append({
                    "text": current_chunk.strip(),
                    "source": source,
                    "chunk_index": chunk_index,
                })
                chunk_index += 1

    return chunks


# ── ChromaDB Management ──

def get_chroma_client(db_path: str | None = None) -> chromadb.ClientAPI:
    """Get or create a persistent ChromaDB client."""
    settings = _load_settings()
    path = db_path or settings.get("chroma_db_path", "./data/chroma_db")

    # Resolve relative to project root
    project_root = Path(__file__).parent.parent.parent
    full_path = (project_root / path).resolve()
    os.makedirs(full_path, exist_ok=True)

    return chromadb.PersistentClient(
        path=str(full_path),
        settings=Settings(anonymized_telemetry=False),
    )


def ingest_product(
    client: chromadb.ClientAPI,
    product_id: str,
    corpus_path: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> int:
    """
    Ingest all documents for a single product into ChromaDB.

    Creates (or replaces) a collection named after the product_id.
    Each chunk is stored with metadata for filtering during retrieval.

    Returns the number of chunks ingested.
    """
    # Load and chunk documents
    docs = load_documents(corpus_path)
    all_chunks = []
    for doc in docs:
        chunks = chunk_document(doc["content"], doc["source"], chunk_size, chunk_overlap)
        all_chunks.extend(chunks)

    if not all_chunks:
        print(f"  ⚠️  No chunks generated for {product_id}")
        return 0

    # Create or reset collection
    # Delete existing collection if it exists, then recreate
    try:
        client.delete_collection(name=product_id)
    except Exception:
        pass
    collection = client.create_collection(
        name=product_id,
        metadata={"description": f"Support docs for {product_id}"},
    )

    # Add chunks to collection
    ids = [f"{product_id}-{c['source']}-{c['chunk_index']}" for c in all_chunks]
    documents = [c["text"] for c in all_chunks]
    metadatas = [{"source": c["source"], "product_id": product_id} for c in all_chunks]

    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
    )

    return len(all_chunks)


def ingest_all_products(db_path: str | None = None) -> dict[str, int]:
    """
    Ingest documentation for all products defined in config/products.yaml.

    Returns a dict of product_id -> number of chunks ingested.
    """
    settings = _load_settings()
    chunk_size = settings.get("chunk_size", 500)
    chunk_overlap = settings.get("chunk_overlap", 50)
    products = _load_products()
    client = get_chroma_client(db_path)

    project_root = Path(__file__).parent.parent.parent
    results = {}

    for product_id, product_config in products.items():
        corpus_path = str(project_root / product_config["corpus_path"])
        print(f"📄 Ingesting {product_config['name']} ({product_id})...")

        count = ingest_product(client, product_id, corpus_path, chunk_size, chunk_overlap)
        results[product_id] = count
        print(f"   ✅ {count} chunks ingested")

    return results


# ── CLI Entry Point ──

if __name__ == "__main__":
    print("🔄 Starting document ingestion...\n")
    results = ingest_all_products()
    print(f"\n✅ Ingestion complete!")
    total = sum(results.values())
    print(f"   Total chunks: {total}")
    for product_id, count in results.items():
        print(f"   • {product_id}: {count} chunks")
