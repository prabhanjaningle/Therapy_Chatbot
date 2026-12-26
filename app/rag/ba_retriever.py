from app.services.embedding_service import embedding_service
from app.rag.vector_store import vector_store


class BARetriever:

    def __init__(self):
        self.vector_store = vector_store
        self.vector_store.initialize_collection()

    def retrieve(self, query, top_k=5):
        """
        Retrieve relevant Behavioral Activation knowledge.
        """

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        # Step 1: Convert user query into an embedding
        query_embedding = embedding_service.embed_query(query)

        # Step 2: Search ChromaDB
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k
        )

        # Step 3: Format retrieved results
        retrieved_chunks = []

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]
        ids = results["ids"][0]

        for chunk_id, document, metadata, distance in zip(
            ids, documents, metadatas, distances
        ):
            retrieved_chunks.append({
                "chunk_id": chunk_id,
                "chunk_text": document,
                "document_id": metadata.get("document_id"),
                "document_title": metadata.get("document_title"),
                "page_number": metadata.get("page_number"),
                "page_reference_id": metadata.get("page_reference_id"),
                "source_url": metadata.get("source_url"),
                "distance": distance
            })

        return retrieved_chunks


# Reusable retriever instance
ba_retriever = BARetriever()