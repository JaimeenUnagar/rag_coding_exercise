"""
Read PDFs from S3, chunk them, write ChunkRecords to a JSONL file.

Usage:
    source venv/bin/activate
    python scripts/run_chunking.py --output data/chunks.jsonl
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ulid import ULID  # noqa: E402

from src.ingestion.s3_reader import read_pdf_bytes  # noqa: E402
from src.ingestion.text_chunker import chunk_pdf_bytes  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/chunks.jsonl")
    args = parser.parse_args()

    manifest_path = Path(__file__).parent.parent / "data" / "manifest.json"
    manifest = json.loads(manifest_path.read_text())

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total_chunks = 0
    total_tokens = 0
    failed = []

    print(f"Processing {len(manifest)} cards...\n")

    with open(output_path, "w") as out_file:
        for card in manifest:
            s3_key = card["s3_key"]
            print(f"  [{card['card_id']}] Reading s3://{s3_key} ...", end=" ", flush=True)

            try:
                pdf_bytes = read_pdf_bytes(s3_key)
                chunks = chunk_pdf_bytes(
                    pdf_bytes=pdf_bytes,
                    document_id=str(ULID()),
                    card_id=card["card_id"],
                    issuer=card["issuer"],
                    card_name=card["card_name"],
                    category=card["category"],
                    source_url=card["source_url"],
                    source_document=s3_key,
                    effective_date=date.fromisoformat(card["effective_date"]),
                )

                for chunk in chunks:
                    out_file.write(chunk.model_dump_json(exclude={"embedding"}) + "\n")

                card_tokens = sum(c.token_count for c in chunks)
                total_chunks += len(chunks)
                total_tokens += card_tokens
                print(f"{len(chunks)} chunks, ~{card_tokens} tokens")

            except Exception as e:
                print(f"FAILED: {e}")
                failed.append(s3_key)

    print(f"\n{'='*50}")
    print(f"Total cards processed : {len(manifest) - len(failed)}/{len(manifest)}")
    print(f"Total chunks created  : {total_chunks}")
    print(f"Total tokens          : {total_tokens:,}")
    print(f"Avg tokens/chunk      : {total_tokens // max(total_chunks, 1)}")
    print(f"Output written to     : {output_path}")

    if failed:
        print(f"\nFailed ({len(failed)}):")
        for f in failed:
            print(f"  - {f}")


if __name__ == "__main__":
    main()
