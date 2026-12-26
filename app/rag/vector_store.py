import json
import numpy as np
import chromadb

from pathlib import Path

from app.core.config import (
    CHROMA_DB_PATH,
    CHROMA_COLLECTION_NAME,
    CHROMA_DISTANCE_METRIC,
    CHROMA_BATCH_SIZE,
)


class VectorStore:

    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=str(CHROMA_DB_PATH)
        )
        self.collection = None

    def initialize_collection(self):
        self.collection = self.client.get_or_create_collection(
            name=CHROMA_COLLECTION_NAME,
            metadata={
                "hnsw:space": CHROMA_DISTANCE_METRIC
            }
        )
        return self.collection

    def get_collection(self):
        if self.collection is None:
            raise RuntimeError(
                "Vector store is not initialized."
            )
        return self.collection

    @staticmethod
    def prepare_metadata(record):
        metadata = {}

        for key, value in record.items():
            if key == "chunk_text":
                continue

            if value is None:
                value = ""
            elif not isinstance(value, (str, int, float, bool)):
                value = str(value)

            metadata[key] = value

        return metadata

    def insert_embeddings(
        self,
        chunk_directory,
        embedding_file
    ):
        collection = self.get_collection()

        chunk_directory = Path(chunk_directory)

        all_chunks = []

        for file in sorted(chunk_directory.glob("*.json")):
            with open(file, encoding="utf-8") as f:
                records = json.load(f)

            all_chunks.extend(records)

        with np.load(embedding_file) as data:
            embedding_ids = data["chunk_ids"].tolist()
            embeddings = data["embeddings"]

        chunk_ids = [
            record["chunk_id"]
            for record in all_chunks
        ]

        if len(chunk_ids) != len(set(chunk_ids)):
            raise ValueError("Duplicate chunk IDs found.")

        if set(chunk_ids) != set(embedding_ids):
            raise ValueError(
                "Chunk IDs and embedding IDs do not match."
            )

        if embeddings.shape != (len(chunk_ids), 384):
            raise ValueError("Invalid embedding dimensions.")

        if not np.isfinite(embeddings).all():
            raise ValueError("Non-finite embedding values found.")

        embedding_map = {
            chunk_id: embeddings[index]
            for index, chunk_id in enumerate(embedding_ids)
        }

        total_inserted = 0

        for start in range(0, len(all_chunks), CHROMA_BATCH_SIZE):

            batch = all_chunks[
                start:start + CHROMA_BATCH_SIZE
            ]

            ids = [
                record["chunk_id"]
                for record in batch
            ]

            documents = [
                record["chunk_text"]
                for record in batch
            ]

            metadatas = [
                self.prepare_metadata(record)
                for record in batch
            ]

            vectors = [
                embedding_map[chunk_id].tolist()
                for chunk_id in ids
            ]

            collection.upsert(
                ids=ids,
                embeddings=vectors,
                documents=documents,
                metadatas=metadatas
            )

            total_inserted += len(batch)

            print(
                f"Processed {total_inserted}/{len(all_chunks)} chunks"
            )

        return total_inserted

    def search(self, query_embedding, top_k=5, where=None):
        """
        Search for semantically similar document chunks.
        """

        collection = self.get_collection()

        query_embedding = np.asarray(
            query_embedding,
            dtype=np.float32
        )

        if query_embedding.shape != (384,):
            raise ValueError(
                "Query embedding must have 384 dimensions."
            )

        if not np.isfinite(query_embedding).all():
            raise ValueError("Invalid query embedding.")

        if top_k <= 0:
            raise ValueError("top_k must be positive.")

        results = collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=min(top_k, collection.count()),
            where=where,
            include=[
                "documents",
                "metadatas",
                "distances"
            ]
        )

        return results


vector_store = VectorStore()