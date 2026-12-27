
from uuid import UUID

from sqlalchemy.orm import Session

from app.database import chat_history
from app.schemas.conversation_memory import (
    ConversationCreate,
    ConversationResponse,
    ConversationMessageCreate,
    ConversationMessageResponse,
)
from app.services.embedding_service import embedding_service
from app.rag.conversation_vector_store import conversation_vector_store
from app.rag.conversation_retriever import conversation_retriever


# --------------------------------------------------
# Conversation Management
# --------------------------------------------------

def create_conversation(
    db: Session,
    user_id: UUID,
    data: ConversationCreate,
) -> ConversationResponse:

    conversation = chat_history.create_conversation(
        db=db,
        user_id=user_id,
        title=data.title,
    )

    return ConversationResponse.model_validate(conversation)


def get_conversation(
    db: Session,
    user_id: UUID,
    conversation_id: UUID,
) -> ConversationResponse | None:

    conversation = chat_history.get_conversation(
        db=db,
        user_id=user_id,
        conversation_id=conversation_id,
    )

    if conversation is None:
        return None

    return ConversationResponse.model_validate(conversation)


def list_conversations(
    db: Session,
    user_id: UUID,
) -> list[ConversationResponse]:

    conversations = chat_history.list_conversations(
        db=db,
        user_id=user_id,
    )

    return [
        ConversationResponse.model_validate(item)
        for item in conversations
    ]


def get_messages(
    db: Session,
    user_id: UUID,
    conversation_id: UUID,
) -> list[ConversationMessageResponse]:

    messages = chat_history.get_conversation_messages(
        db=db,
        user_id=user_id,
        conversation_id=conversation_id,
    )

    return [
        ConversationMessageResponse.model_validate(message)
        for message in messages
    ]


# --------------------------------------------------
# Conversation Message Management
# --------------------------------------------------

def add_message(
    db: Session,
    user_id: UUID,
    conversation_id: UUID,
    data: ConversationMessageCreate,
) -> ConversationMessageResponse | None:

    # Step 1: Store message in PostgreSQL
    message = chat_history.add_message(
        db=db,
        user_id=user_id,
        conversation_id=conversation_id,
        role=data.role,
        content=data.content,
    )

    if message is None:
        return None

    # Step 2: Generate message embedding
    embedding = embedding_service.embed_documents(
        [message.content]
    )[0]

    # Step 3: Prepare searchable metadata
    metadata = {
        "user_id": str(message.user_id),
        "conversation_id": str(message.conversation_id),
        "role": message.role,
        "created_at": message.created_at.isoformat(),
        "sequence_number": message.sequence_number,
    }

    # Step 4: Initialize and update ChromaDB
    conversation_vector_store.initialize_collection()

    conversation_vector_store.add_message(
        message_id=message.message_id,
        content=message.content,
        embedding=embedding,
        metadata=metadata,
    )

    return ConversationMessageResponse.model_validate(message)


# --------------------------------------------------
# Safety Exchange Persistence
# --------------------------------------------------

def add_safety_exchange(
    db: Session,
    user_id: UUID,
    user_content: str,
    assistant_content: str,
    conversation_id: UUID | None = None,
    title: str | None = None,
) -> tuple[
    ConversationResponse,
    ConversationMessageResponse,
    ConversationMessageResponse,
] | None:
    """
    Persist a safety-intercepted exchange in PostgreSQL.

    Both messages are saved atomically.
    Safety messages are intentionally excluded from ChromaDB.
    """

    result = chat_history.save_safety_exchange(
        db=db,
        user_id=user_id,
        user_content=user_content,
        assistant_content=assistant_content,
        conversation_id=conversation_id,
        title=title,
    )

    if result is None:
        return None

    conversation, user_message, assistant_message = result

    return (
        ConversationResponse.model_validate(conversation),
        ConversationMessageResponse.model_validate(user_message),
        ConversationMessageResponse.model_validate(assistant_message),
    )


# --------------------------------------------------
# Conversation Semantic Search
# --------------------------------------------------

def search_conversations(
    query: str,
    user_id: UUID,
    top_k: int = 5,
) -> list[dict]:

    conversation_retriever.initialize()

    return conversation_retriever.retrieve(
        query=query,
        user_id=user_id,
        top_k=top_k,
    )


# --------------------------------------------------
# Conversation Message Deletion
# --------------------------------------------------

def delete_message(
    db: Session,
    user_id: UUID,
    message_id: UUID,
) -> bool:

    # Step 1: Verify message ownership
    message = chat_history.get_message(
        db=db,
        user_id=user_id,
        message_id=message_id,
    )

    if message is None:
        return False

    # Step 2: Delete from PostgreSQL
    deleted = chat_history.delete_message(
        db=db,
        user_id=user_id,
        message_id=message_id,
    )

    if not deleted:
        return False

    # Step 3: Delete from ChromaDB
    conversation_vector_store.initialize_collection()

    conversation_vector_store.delete_message(
        message_id=message_id
    )

    return True


# --------------------------------------------------
# Conversation Deletion
# --------------------------------------------------

def delete_conversation(
    db: Session,
    user_id: UUID,
    conversation_id: UUID,
) -> bool:

    # Step 1: Verify conversation ownership
    conversation = chat_history.get_conversation(
        db=db,
        user_id=user_id,
        conversation_id=conversation_id,
    )

    if conversation is None:
        return False

    # Step 2: Delete conversation and messages from PostgreSQL
    deleted = chat_history.delete_conversation(
        db=db,
        user_id=user_id,
        conversation_id=conversation_id,
    )

    if not deleted:
        return False

    # Step 3: Delete all associated vectors from ChromaDB
    conversation_vector_store.initialize_collection()

    conversation_vector_store.delete_conversation(
        user_id=str(user_id),
        conversation_id=str(conversation_id),
    )

    return True


# --------------------------------------------------
# Conversation Index Recovery
# --------------------------------------------------

def rebuild_conversation_index(
    db: Session,
    batch_size: int = 32,
) -> dict:
    """
    Rebuild the conversation ChromaDB index from PostgreSQL.

    PostgreSQL is the source of truth.

    Only messages marked is_indexable=True are restored.
    Safety-intercepted exchanges are excluded.
    """

    if batch_size <= 0:
        raise ValueError("Batch size must be positive.")

    # Step 1: Fetch only indexable PostgreSQL messages
    messages = chat_history.get_all_messages(db)

    # Step 2: Generate embeddings in batches
    indexed_records = []

    for start in range(0, len(messages), batch_size):
        batch = messages[start:start + batch_size]

        contents = [
            message.content
            for message in batch
        ]

        embeddings = embedding_service.embed_documents(
            contents
        )

        if len(embeddings) != len(batch):
            raise RuntimeError(
                "Embedding count does not match message count."
            )

        for message, embedding in zip(batch, embeddings):
            metadata = {
                "user_id": str(message.user_id),
                "conversation_id": str(message.conversation_id),
                "role": message.role,
                "created_at": message.created_at.isoformat(),
                "sequence_number": message.sequence_number,
            }

            indexed_records.append(
                (message, embedding, metadata)
            )

    # Step 3: Initialize conversation collection
    conversation_vector_store.initialize_collection()

    collection = conversation_vector_store.get_collection()

    # Step 4: Remove existing vectors
    existing = collection.get()

    existing_ids = existing["ids"]

    for start in range(0, len(existing_ids), 500):
        collection.delete(
            ids=existing_ids[start:start + 500]
        )

    # Step 5: Rebuild vectors from PostgreSQL
    for message, embedding, metadata in indexed_records:
        conversation_vector_store.add_message(
            message_id=message.message_id,
            content=message.content,
            embedding=embedding,
            metadata=metadata,
        )

    return {
        "postgres_messages": len(messages),
        "vectors_indexed": len(indexed_records),
        "status": "success",
    }
