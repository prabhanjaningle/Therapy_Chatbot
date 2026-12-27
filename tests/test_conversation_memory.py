from app.database.chat_history import (
    create_conversation,
    add_message,
    get_conversation_messages,
    save_safety_exchange,
    get_conversation,
)
from app.database.models import Conversation


def test_conversation_message_creation_and_order(db, test_user):

    conversation = create_conversation(
        db,
        test_user.user_id,
        title="Behavioral Activation Session",
    )

    assert conversation.title == "Behavioral Activation Session"
    assert conversation.user_id == test_user.user_id

    first_message = add_message(
        db,
        test_user.user_id,
        conversation.conversation_id,
        "user",
        "I went for a walk today.",
    )

    second_message = add_message(
        db,
        test_user.user_id,
        conversation.conversation_id,
        "assistant",
        "That sounds like a positive activity.",
    )

    assert first_message.sequence_number == 1
    assert second_message.sequence_number == 2

    messages = get_conversation_messages(
        db,
        test_user.user_id,
        conversation.conversation_id,
    )

    assert len(messages) == 2
    assert messages[0].role == "user"
    assert messages[1].role == "assistant"
from uuid import uuid4

from app.database.chat_history import (
    get_conversation,
    get_message,
    delete_message,
    delete_conversation,
)


def test_conversation_user_isolation_and_deletion(db, test_user):

    conversation = create_conversation(
        db,
        test_user.user_id,
        title="Private Conversation",
    )

    message = add_message(
        db,
        test_user.user_id,
        conversation.conversation_id,
        "user",
        "I completed my planned activity.",
    )

    other_user_id = uuid4()

    # Verify user isolation
    assert get_conversation(
        db, other_user_id, conversation.conversation_id
    ) is None

    assert get_message(
        db, other_user_id, message.message_id
    ) is None

    # Verify unauthorized deletion is rejected
    assert delete_conversation(
        db, other_user_id, conversation.conversation_id
    ) is False

    # Delete message
    assert delete_message(
        db, test_user.user_id, message.message_id
    ) is True

    assert get_message(
        db, test_user.user_id, message.message_id
    ) is None

    # Delete conversation
    assert delete_conversation(
        db, test_user.user_id, conversation.conversation_id
    ) is True

    assert get_conversation(
        db, test_user.user_id, conversation.conversation_id
    ) is None

def test_save_safety_exchange_to_existing_conversation(db, test_user):
    conversation = create_conversation(
        db,
        test_user.user_id,
        title="Safety Session",
    )

    result = save_safety_exchange(
        db=db,
        user_id=test_user.user_id,
        conversation_id=conversation.conversation_id,
        user_content="I need urgent help.",
        assistant_content="Please contact appropriate support.",
    )

    assert result is not None

    saved_conversation, user_message, assistant_message = result

    assert saved_conversation.conversation_id == conversation.conversation_id
    assert user_message.role == "user"
    assert assistant_message.role == "assistant"
    assert user_message.sequence_number == 1
    assert assistant_message.sequence_number == 2

    messages = get_conversation_messages(
        db,
        test_user.user_id,
        conversation.conversation_id,
    )

    assert len(messages) == 2
    assert messages[0].content == "I need urgent help."
    assert messages[1].content == "Please contact appropriate support."


def test_save_safety_exchange_creates_new_conversation(db, test_user):
    result = save_safety_exchange(
        db=db,
        user_id=test_user.user_id,
        user_content="I am feeling unsafe.",
        assistant_content="Please seek immediate support.",
        title="Safety Conversation",
    )

    assert result is not None

    conversation, user_message, assistant_message = result

    assert conversation.user_id == test_user.user_id
    assert conversation.title == "Safety Conversation"
    assert user_message.conversation_id == conversation.conversation_id
    assert assistant_message.conversation_id == conversation.conversation_id
    assert user_message.sequence_number == 1
    assert assistant_message.sequence_number == 2


def test_save_safety_exchange_rejects_another_users_conversation(
    db, test_user
):
    conversation = create_conversation(
        db,
        test_user.user_id,
        title="Private Conversation",
    )

    other_user_id = uuid4()

    result = save_safety_exchange(
        db=db,
        user_id=other_user_id,
        conversation_id=conversation.conversation_id,
        user_content="Unauthorized message",
        assistant_content="Safety response",
    )

    assert result is None

    messages = get_conversation_messages(
        db,
        test_user.user_id,
        conversation.conversation_id,
    )

    assert messages == []


def test_save_safety_exchange_rolls_back_on_commit_failure(
    db, test_user, monkeypatch
):
    original_commit = db.commit

    def failing_commit():
        raise RuntimeError("Simulated database commit failure")

    monkeypatch.setattr(db, "commit", failing_commit)

    try:
        save_safety_exchange(
            db=db,
            user_id=test_user.user_id,
            user_content="I need help.",
            assistant_content="Please contact support.",
            title="Should Not Persist",
        )
        assert False, "Expected database failure"
    except RuntimeError as exc:
        assert "Simulated database commit failure" in str(exc)

    monkeypatch.setattr(db, "commit", original_commit)

    db.rollback()

    conversations = db.query(Conversation).filter(
        Conversation.user_id == test_user.user_id,
        Conversation.title == "Should Not Persist",
    ).all()

    assert conversations == []