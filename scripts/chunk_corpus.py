"""Run from any working directory: python scripts/chunk_corpus.py."""

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.chunking import build_corpus


if __name__ == "__main__":
    try:
        report = build_corpus(ROOT)
    except (OSError, ValueError, ImportError) as error:
        raise SystemExit(f"Chunking failed: {error}") from error
    print(json.dumps({k: v for k, v in report.items() if k != "samples"}, indent=2))
    print("Five full sample chunks: data/processed/chunking_report.json")
