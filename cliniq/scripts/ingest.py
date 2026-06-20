#!/usr/bin/env python
"""
scripts/ingest.py
Run the full ingestion pipeline to index PDFs into ChromaDB.

Usage:
    python scripts/ingest.py                # incremental (keeps existing vectors)
    python scripts/ingest.py --reset        # wipe & rebuild from scratch
    python scripts/ingest.py --pdf-dir /path/to/pdfs
"""
import argparse
import sys
from pathlib import Path

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ingestion import ingest_pipeline
from app.database import seed_database


def main():
    parser = argparse.ArgumentParser(description="ClinIQ ingestion pipeline")
    parser.add_argument("--reset", action="store_true",
                        help="Delete and rebuild the vector store from scratch.")
    parser.add_argument("--pdf-dir", type=Path, default=None,
                        help="Override the default PDF directory.")
    args = parser.parse_args()

    print("=== ClinIQ Ingestion Pipeline ===\n")
    seed_database()

    if args.pdf_dir:
        from app.config import settings
        settings.pdf_dir = args.pdf_dir

    ingest_pipeline(reset=args.reset)
    print("Done. You can now run the CLI or API server.")


if __name__ == "__main__":
    main()
