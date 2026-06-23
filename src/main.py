"""
Entry point for the Support Triage Agent.

Usage:
    python -m src.main           # Launch the terminal UI
    python -m src.main --ingest  # Ingest docs into ChromaDB first, then launch
"""

import argparse
import sys

from .ui import TriageApp
from .rag.pipeline import ingest_all_products


def main():
    parser = argparse.ArgumentParser(description="Support Triage Agent")
    parser.add_argument(
        "--ingest",
        action="store_true",
        help="Ingest corpus documents into ChromaDB before launching the UI.",
    )
    args = parser.parse_args()

    if args.ingest:
        print("🔄 Ingesting documents...\n")
        results = ingest_all_products()
        total = sum(results.values())
        print(f"\n✅ Ingestion complete! {total} total chunks.")
        for product_id, count in results.items():
            print(f"   • {product_id}: {count} chunks")
        print()

    # Launch the terminal UI
    app = TriageApp()
    app.run()


if __name__ == "__main__":
    main()
