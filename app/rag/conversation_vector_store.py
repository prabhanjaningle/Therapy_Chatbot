import numpy as np
import chromadb

from app.core.config import (
    CHROMA_DB_PATH,
    CONVERSATION_CHROMA_COLLECTION_NAME,
    CHROMA_DISTANCE_METRIC,
)


class ConversationVectorStore:

    def __init__(self, db_path=None):
        if db_path is None:
            db_path = CHROMA_DB_PATH

        self.client = chromadb.PersistentClient(
            path=str(db_path)
        )
        self.collection = None

    def initialize_collection(self):
        self.collection = self.client.get_or_create_collection(
            name=CONVERSATION_CHROMA_COLLECTION_NAME,
            metadata={
                "hnsw:space": CHROMA_DISTANCE_METRIC
            }
        )
        return self.collection

    def get_collection(self):
        if self.collection is None:
            raise RuntimeError(
                "Conversation vector store is not initialized."
            )
        return self.collection

    def add_message(
        self,
        message_id,
        content,
        embedding,
        metadata
    ):
        collection = self.get_collection()

        embedding = np.asarray(
            embedding,
            dtype=np.float32
        )

        if embedding.shape != (384,):
            raise ValueError(
                "Message embedding must have 384 dimensions."
            )

        if not np.isfinite(embedding).all():
            raise ValueError("Invalid embedding values.")

        required_fields = {
            "user_id",
            "conversation_id",
            "role",
            "created_at",
            "sequence_number",
        }

        if not required_fields.issubset(metadata):
            raise ValueError("Missing required message metadata.")

        collection.upsert(
            ids=[str(message_id)],
            embeddings=[embedding.tolist()],
            documents=[content],
            metadatas=[metadata],
        )

    def search(self, query_embedding, user_id, top_k=5):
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

        count = collection.count()

        if count == 0:
            return {
                "ids": [[]],
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]],
            }

        return collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=min(top_k, count),
            where={"user_id": str(user_id)},
            include=[
                "documents",
                "metadatas",
                "distances",
            ],
        )

    def delete_message(self, message_id):
        collection = self.get_collection()

        collection.delete(
            ids=[str(message_id)]
        )

    def delete_conversation(self, user_id, conversation_id):
        collection = self.get_collection()

        collection.delete(
            where={
                "$and": [
                    {"user_id": str(user_id)},
                    {"conversation_id": str(conversation_id)},
                ]
            }
        )


conversation_vector_store = ConversationVectorStore()