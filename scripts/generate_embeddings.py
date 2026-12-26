import json
import time
import psutil
import numpy as np

from pathlib import Path
from datetime import datetime, timezone

from app.services.embedding_service import embedding_service
from app.core.config import (
    EMBEDDING_MODEL,
    EMBEDDING_DEVICE,
    EMBEDDING_DIMENSION,
    EMBEDDING_BATCH_SIZE,
)

CHUNK_DIR = Path("data/processed/chunks")
OUTPUT_DIR = Path("data/processed/embeddings")

OUTPUT_FILE = OUTPUT_DIR / "document_embeddings.npz"
REPORT_FILE = OUTPUT_DIR / "embedding_report.json"

CHUNKS_PER_BATCH = 100


def main():
    start_time = time.time()
    process = psutil.Process()

    files = sorted(CHUNK_DIR.glob("*.json"))

    chunks = []

    for file in files:
        data = json.loads(file.read_text(encoding="utf-8"))
        chunks.extend(data)

    print(f"Documents found: {len(files)}")
    print(f"Total chunks found: {len(chunks)}")

    chunk_ids = []
    embeddings_list = []

    for start in range(0, len(chunks), CHUNKS_PER_BATCH):
        batch = chunks[start:start + CHUNKS_PER_BATCH]

        texts = [chunk["chunk_text"] for chunk in batch]
        ids = [chunk["chunk_id"] for chunk in batch]

        vectors = embedding_service.embed_documents(texts)

        if vectors.shape != (len(batch), EMBEDDING_DIMENSION):
            raise ValueError("Unexpected embedding dimensions.")

        if not np.isfinite(vectors).all():
            raise ValueError("Invalid values detected.")

        embeddings_list.append(vectors)
        chunk_ids.extend(ids)

        completed = len(chunk_ids)

        print(
            f"Embedded: {completed}/{len(chunks)} "
            f"({completed / len(chunks) * 100:.1f}%)"
        )

    embeddings = np.vstack(embeddings_list)

    if len(chunk_ids) != len(chunks):
        raise ValueError("Chunk ID count mismatch.")

    if len(set(chunk_ids)) != len(chunk_ids):
        raise ValueError("Duplicate chunk IDs detected.")

    if embeddings.shape != (len(chunks), EMBEDDING_DIMENSION):
        raise ValueError("Final embedding shape mismatch.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    np.savez_compressed(
        OUTPUT_FILE,
        chunk_ids=np.array(chunk_ids),
        embeddings=embeddings,
    )

    elapsed = time.time() - start_time

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": EMBEDDING_MODEL,
        "device": EMBEDDING_DEVICE,
        "dimensions": EMBEDDING_DIMENSION,
        "batch_size": EMBEDDING_BATCH_SIZE,
        "documents_processed": len(files),
        "chunks_processed": len(chunks),
        "embedding_shape": list(embeddings.shape),
        "dtype": str(embeddings.dtype),
        "all_finite": bool(np.isfinite(embeddings).all()),
        "unique_chunk_ids": len(set(chunk_ids)),
        "elapsed_seconds": round(elapsed, 2),
        "memory_usage_mb": round(
            process.memory_info().rss / (1024 * 1024), 2
        ),
        "output_file": str(OUTPUT_FILE),
    }

    REPORT_FILE.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\nEmbedding generation successful.")
    print(json.dumps(report, indent=4))


if __name__ == "__main__":
    main()