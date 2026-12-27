from app.services.embedding_service import embedding_service
from app.rag.conversation_vector_store import conversation_vector_store


class ConversationRetriever:

    def __init__(self):
        self.embedding_service = embedding_service
        self.vector_store = conversation_vector_store

    def initialize(self):
        self.vector_store.initialize_collection()

    def retrieve(self, query, user_id, top_k=5):

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        if user_id is None:
            raise ValueError("User ID is required.")

        if top_k <= 0:
            raise ValueError("top_k must be positive.")

        query_embedding = self.embedding_service.embed_query(
            query.strip()
        )

        results = self.vector_store.search(
            query_embedding=query_embedding,
            user_id=user_id,
            top_k=top_k,
        )

        retrieved_messages = []

        for index, message_id in enumerate(results["ids"][0]):

            retrieved_messages.append({
                "message_id": message_id,
                "content": results["documents"][0][index],
                "metadata": results["metadatas"][0][index],
                "distance": results["distances"][0][index],
            })

        return retrieved_messages


conversation_retriever = ConversationRetriever()