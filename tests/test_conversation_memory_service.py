import numpy as np

from app.schemas.conversation_memory import (
    ConversationCreate,
    ConversationMessageCreate,
)
from app.services import conversation_memory_service as service


def test_service_add_message_indexes_in_chromadb(
    db, test_user, conversation_store, monkeypatch
):
    # Use isolated ChromaDB for this test
    monkeypatch.setattr(
        service,
        "conversation_vector_store",
        conversation_store,
    )

    # Avoid loading the real embedding model
    monkeypatch.setattr(
        service.embedding_service,
        "embed_documents",
        lambda texts: [
            np.ones(384, dtype=np.float32)
            for _ in texts
        ],
    )

    conversation = service.create_conversation(
        db,
        test_user.user_id,
        ConversationCreate(title="Service Integration Test"),
    )

    message = service.add_message(
        db,
        test_user.user_id,
        conversation.conversation_id,
        ConversationMessageCreate(
            role="user",
            content="I completed my morning walk.",
        ),
    )

    assert message is not None
    assert message.content == "I completed my morning walk."

    # Verify PostgreSQL storage
    stored_messages = service.get_messages(
        db,
        test_user.user_id,
        conversation.conversation_id,
    )

    assert len(stored_messages) == 1

    # Verify ChromaDB indexing
    collection = conversation_store.get_collection()

    assert collection.count() == 1

    result = collection.get(
        ids=[str(message.message_id)],
        include=["documents", "metadatas"],
    )

    assert result["documents"][0] == message.content
    assert result["metadatas"][0]["user_id"] == str(test_user.user_id)

def test_service_search_respects_user_isolation(
    conversation_store, monkeypatch
):
    from uuid import uuid4

    user_1 = uuid4()
    user_2 = uuid4()

    embedding = np.ones(384, dtype=np.float32)

    # Insert messages for two different users
    for user_id, content in [
        (user_1, "I enjoy morning walks."),
        (user_2, "I enjoy reading books."),
    ]:
        conversation_store.add_message(
            message_id=uuid4(),
            content=content,
            embedding=embedding,
            metadata={
                "user_id": str(user_id),
                "conversation_id": str(uuid4()),
                "role": "user",
                "created_at": "2026-12-27T10:00:00",
                "sequence_number": 1,
            },
        )

    # Use isolated vector store
    monkeypatch.setattr(
        service.conversation_retriever,
        "vector_store",
        conversation_store,
    )

    # Avoid real embedding inference
    monkeypatch.setattr(
        service.embedding_service,
        "embed_query",
        lambda query: embedding,
    )

    results = service.search_conversations(
        query="What activities do I enjoy?",
        user_id=user_1,
        top_k=5,
    )

    assert len(results) == 1
    assert results[0]["content"] == "I enjoy morning walks."
    assert results[0]["metadata"]["user_id"] == str(user_1)

def test_service_delete_message(
    db, test_user, conversation_store, monkeypatch
):
    monkeypatch.setattr(
        service,
        "conversation_vector_store",
        conversation_store,
    )

    monkeypatch.setattr(
        service.embedding_service,
        "embed_documents",
        lambda texts: [
            np.ones(384, dtype=np.float32)
            for _ in texts
        ],
    )

    conversation = service.create_conversation(
        db,
        test_user.user_id,
        ConversationCreate(title="Deletion Test"),
    )

    message = service.add_message(
        db,
        test_user.user_id,
        conversation.conversation_id,
        ConversationMessageCreate(
            role="user",
            content="Message to be deleted.",
        ),
    )

    assert conversation_store.get_collection().count() == 1

    deleted = service.delete_message(
        db,
        test_user.user_id,
        message.message_id,
    )

    assert deleted is True

    # Verify PostgreSQL deletion
    assert service.get_messages(
        db,
        test_user.user_id,
        conversation.conversation_id,
    ) == []

    # Verify ChromaDB deletion
    assert conversation_store.get_collection().count() == 0

def test_service_delete_conversation(
    db, test_user, conversation_store, monkeypatch
):
    monkeypatch.setattr(
        service,
        "conversation_vector_store",
        conversation_store,
    )

    monkeypatch.setattr(
        service.embedding_service,
        "embed_documents",
        lambda texts: [
            np.ones(384, dtype=np.float32)
            for _ in texts
        ],
    )

    conversation = service.create_conversation(
        db,
        test_user.user_id,
        ConversationCreate(title="Conversation Deletion Test"),
    )

    for content in [
        "I went for a walk.",
        "I felt better afterward.",
    ]:
        service.add_message(
            db,
            test_user.user_id,
            conversation.conversation_id,
            ConversationMessageCreate(
                role="user",
                content=content,
            ),
        )

    assert conversation_store.get_collection().count() == 2

    deleted = service.delete_conversation(
        db,
        test_user.user_id,
        conversation.conversation_id,
    )

    assert deleted is True

    # Verify PostgreSQL deletion
    assert service.get_conversation(
        db,
        test_user.user_id,
        conversation.conversation_id,
    ) is None

    assert service.get_messages(
        db,
        test_user.user_id,
        conversation.conversation_id,
    ) == []

    # Verify ChromaDB deletion
    assert conversation_store.get_collection().count() == 0

def test_rebuild_conversation_index(
    db, test_user, conversation_store, monkeypatch
):
    monkeypatch.setattr(
        service,
        "conversation_vector_store",
        conversation_store,
    )

    monkeypatch.setattr(
        service.embedding_service,
        "embed_documents",
        lambda texts: [
            np.ones(384, dtype=np.float32)
            for _ in texts
        ],
    )

    conversation = service.create_conversation(
        db,
        test_user.user_id,
        ConversationCreate(title="Index Recovery Test"),
    )

    for content in [
        "I completed my morning walk.",
        "I read a book in the evening.",
    ]:
        service.add_message(
            db,
            test_user.user_id,
            conversation.conversation_id,
            ConversationMessageCreate(
                role="user",
                content=content,
            ),
        )

    collection = conversation_store.get_collection()

    assert collection.count() == 2

    # Simulate loss of all ChromaDB vectors
    existing_ids = collection.get()["ids"]
    collection.delete(ids=existing_ids)

    assert collection.count() == 0

    # Rebuild the index from PostgreSQL
    result = service.rebuild_conversation_index(
        db,
        batch_size=2,
    )

    assert result["postgres_messages"] == 2
    assert result["vectors_indexed"] == 2
    assert result["status"] == "success"

    # Verify recovered vectors
    assert collection.count() == 2

    recovered = collection.get(
        include=["documents", "metadatas"]
    )

    assert len(recovered["documents"]) == 2
    assert all(
        item["user_id"] == str(test_user.user_id)
        for item in recovered["metadatas"]
    )

def test_service_add_safety_exchange_does_not_index_in_chromadb(
    db, test_user, conversation_store, monkeypatch
):
    monkeypatch.setattr(
        service,
        "conversation_vector_store",
        conversation_store,
    )

    def unexpected_embedding(*args, **kwargs):
        raise AssertionError(
            "Safety messages must not generate embeddings."
        )

    monkeypatch.setattr(
        service.embedding_service,
        "embed_documents",
        unexpected_embedding,
    )

    result = service.add_safety_exchange(
        db=db,
        user_id=test_user.user_id,
        user_content="I need urgent help.",
        assistant_content="Please contact appropriate support.",
        title="Safety Session",
    )

    assert result is not None

    conversation, user_message, assistant_message = result

    assert conversation.title == "Safety Session"
    assert user_message.role == "user"
    assert assistant_message.role == "assistant"
    assert user_message.content == "I need urgent help."
    assert assistant_message.content == "Please contact appropriate support."

    # Both messages must be saved in PostgreSQL.
    stored_messages = service.get_messages(
        db,
        test_user.user_id,
        conversation.conversation_id,
    )

    assert len(stored_messages) == 2

    # Safety messages must not be indexed in ChromaDB.
    assert conversation_store.get_collection().count() == 0


def test_service_add_safety_exchange_rejects_unauthorized_conversation(
    db, test_user
):
    from uuid import uuid4

    result = service.add_safety_exchange(
        db=db,
        user_id=uuid4(),
        conversation_id=service.create_conversation(
            db,
            test_user.user_id,
            ConversationCreate(title="Private Session"),
        ).conversation_id,
        user_content="Unauthorized content.",
        assistant_content="Safety response.",
    )

    assert result is None
