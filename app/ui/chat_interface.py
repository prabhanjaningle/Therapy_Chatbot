import streamlit as st
from datetime import datetime, date, time
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from app.core.config import DEV_USER_ID
from app.database.db import SessionLocal
from app.database.models import User
from app.services.chat_service import chat_service
from app.services import conversation_memory_service
import pandas as pd

from app.schemas.user_memory import (
    MoodEntryCreate,
    GoalCreate,
    GoalUpdate,
    ActivityCreate,
    ActivityUpdate,
)

from app.services.user_memory_service import (
    list_activities,
    list_goals,
    list_mood_entries,
    create_mood_entry,
    create_goal,
    update_goal,
    create_activity,
    update_activity,
)


def verify_development_user() -> UUID:
    if not DEV_USER_ID:
        raise ValueError("DEV_USER_ID is not configured.")

    user_id = UUID(DEV_USER_ID)

    with SessionLocal() as db:
        user = (
            db.query(User)
            .filter(User.user_id == user_id)
            .first()
        )

        if user is None:
            raise ValueError("Development user does not exist.")

    return user_id


def initialize_session():
    defaults = {
    "user_id": None,
    "conversation_id": None,
    "navigation_page": "Chat",
    "confirm_delete_conversation": False,
}

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def apply_custom_styles():
    st.markdown(
        """
        <style>
        /* ---------- Global application ---------- */
        .stApp {
            background: #f8fafc;
            color: #1e293b;
            font-family: "Inter", sans-serif;
        }

        .block-container {
            max-width: 1150px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        /* ---------- Sidebar ---------- */
        section[data-testid="stSidebar"] {
            background: #ffffff;
            border-right: 1px solid #e2e8f0;
        }

        section[data-testid="stSidebar"] > div {
            background: #ffffff;
        }

        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] span {
            color: #263449;
        }

        /* ---------- Sidebar buttons ---------- */
        section[data-testid="stSidebar"] .stButton > button {
            background: #ffffff;
            color: #263449 !important;
            border: 1px solid #e2e8f0;
            border-radius: 9px;
            padding: 0.55rem 0.8rem;
            font-weight: 500;
            text-align: left;
            transition: all 0.2s ease;
        }

        section[data-testid="stSidebar"] .stButton > button p,
        section[data-testid="stSidebar"] .stButton > button span {
            color: #263449 !important;
        }

        section[data-testid="stSidebar"] .stButton > button:hover {
            background: #eff6ff;
            border-color: #93c5fd;
            color: #1d4ed8 !important;
        }

        section[data-testid="stSidebar"] .stButton > button:focus {
            border-color: #3b82f6;
            box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.15);
        }

        /* ---------- Primary buttons ---------- */
        .stButton > button[kind="primary"] {
            background: #2563eb;
            color: #ffffff !important;
            border: 1px solid #2563eb;
            border-radius: 9px;
            font-weight: 600;
        }

        .stButton > button[kind="primary"] p,
        .stButton > button[kind="primary"] span {
            color: #ffffff !important;
        }

        /* ---------- Main content ---------- */
        h1, h2, h3 {
            color: #172554;
            font-weight: 650;
        }

        .app-subtitle {
            color: #64748b;
            font-size: 1rem;
            margin-top: -10px;
            margin-bottom: 1.5rem;
        }

        /* ---------- Chat messages ---------- */
        [data-testid="stChatMessage"] {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 1rem;
            margin-bottom: 0.8rem;
        }

       /* ---------- Chat input ---------- */
    [data-testid="stChatInput"] {
        background: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 12px !important;
    }

    [data-testid="stChatInput"] textarea {
        color: #1e293b !important;
        background: #ffffff !important;
        caret-color: #2563eb !important;
        -webkit-text-fill-color: #1e293b !important;
    }

    [data-testid="stChatInput"] textarea::placeholder {
        color: #64748b !important;
        -webkit-text-fill-color: #64748b !important;
        opacity: 1 !important;
    }

    [data-testid="stChatInput"] button {
        background: #2563eb !important;
        color: #ffffff !important;
        border-radius: 9px !important;
    }

[data-testid="stChatInput"]:focus-within {
    border-color: #2563eb !important;
    box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.12) !important;
}
        /* ---------- Alerts ---------- */
        [data-testid="stAlert"] {
            border-radius: 10px;
        }

        /* ---------- Dividers ---------- */
        hr {
            border-color: #e2e8f0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def load_conversations(user_id):
    with SessionLocal() as db:
        return conversation_memory_service.list_conversations(
            db=db,
            user_id=user_id,
        )


def load_messages(user_id, conversation_id):
    with SessionLocal() as db:
        return conversation_memory_service.get_messages(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
        )


def render_sidebar():
    with st.sidebar:
        st.title("🌱 BA Companion")
        st.caption("Behavioral Activation Support")

        st.divider()

        page = st.radio(
            "Navigation",
            ["Chat", "Memory Dashboard"],
            key="navigation_page",
        )

        st.divider()

        if page == "Chat":
            st.subheader("Conversations")

            if st.button(
                "＋ New Conversation",
                use_container_width=True,
            ):
                st.session_state.conversation_id = None
                st.rerun()

            try:
                conversations = load_conversations(
                    UUID(st.session_state.user_id)
                )

                for conversation in conversations:
                    title = (
                        conversation.title
                        or "New Conversation"
                    )

                    if len(title) > 30:
                        title = title[:30] + "..."

                    is_selected = (
                        str(conversation.conversation_id)
                        == str(st.session_state.conversation_id)
                    )

                    label = (
                        f"● {title}"
                        if is_selected
                        else title
                    )

                    if st.button(
                        label,
                        key=f"conversation_{conversation.conversation_id}",
                        use_container_width=True,
                    ):
                        st.session_state.conversation_id = (
                            conversation.conversation_id
                        )
                        st.rerun()
                                    # Delete selected conversation
                if st.session_state.conversation_id is not None:
                    st.divider()

                    if st.button(
                        "🗑️ Delete Selected Conversation",
                        use_container_width=True,
                    ):
                        st.session_state.confirm_delete_conversation = True

                    if st.session_state.confirm_delete_conversation:
                        st.warning(
                            "This permanently deletes the selected conversation."
                        )

                        confirm_col, cancel_col = st.columns(2)

                        with confirm_col:
                            if st.button("Confirm", type="primary"):
                                try:
                                    with SessionLocal() as db:
                                        deleted = conversation_memory_service.delete_conversation(
                                            db=db,
                                            user_id=UUID(st.session_state.user_id),
                                            conversation_id=UUID(
                                                str(st.session_state.conversation_id)
                                            ),
                                        )

                                    if deleted:
                                        st.session_state.conversation_id = None
                                        st.success("Conversation deleted.")
                                    else:
                                        st.error("Conversation not found.")

                                except Exception as exc:
                                    st.error(f"Deletion failed: {exc}")

                                st.session_state.confirm_delete_conversation = False
                                st.rerun()

                        with cancel_col:
                            if st.button("Cancel"):
                                st.session_state.confirm_delete_conversation = False
                                st.rerun()

            except SQLAlchemyError:
                st.error("Unable to load conversation history.")

        st.divider()

        st.caption("Educational and self-management support.")
        st.info(
            "This application is not a substitute for "
            "professional mental healthcare."
        )

        return page


def render_safety_notice(result):
    if result.get("intercepted"):
        st.warning(
            "Your message was handled by the safety system. "
            "The response below is a predefined safety response."
        )

    elif result.get("blocked"):
        st.warning(
            "The generated response was blocked by the "
            "output safety system."
        )


def render_chat_page():
    st.title("💬 Conversation")

    st.markdown(
        '<p class="app-subtitle">'
        'A supportive space to reflect and explore activities.'
        '</p>',
        unsafe_allow_html=True,
    )

    user_id = UUID(st.session_state.user_id)
    conversation_id = st.session_state.conversation_id

    # Load existing conversation messages.
    messages = []

    if conversation_id is not None:
        try:
            messages = load_messages(
                user_id,
                conversation_id,
            )
        except SQLAlchemyError:
            st.error("Unable to load this conversation.")
            return

    # Display previous messages.
    for message in messages:
        with st.chat_message(message.role):
            st.markdown(message.content)

    # Chat input.
    prompt = st.chat_input(
        "Share what's on your mind..."
    )

    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)

        try:
            with st.spinner(
                "Thinking and retrieving relevant context..."
            ):
                with SessionLocal() as db:
                    result = chat_service.process_message(
                        db=db,
                        user_id=user_id,
                        message=prompt,
                        conversation_id=conversation_id,
                    )

            new_conversation_id = result.get(
                "conversation_id"
            )

            if new_conversation_id is not None:
                st.session_state.conversation_id = (
                    new_conversation_id
                )

            render_safety_notice(result)

            with st.chat_message("assistant"):
                st.markdown(result["response"])

            st.rerun()

        except SQLAlchemyError:
            st.error(
                "A database error occurred. "
                "Please try again."
            )

        except Exception:
            st.error(
                "Unable to process your message. "
                "Check that PostgreSQL, ChromaDB and Ollama "
                "are running, then try again."
            )

def render_memory_dashboard():
    st.title("📊 Memory Dashboard")

    st.markdown(
        '<p class="app-subtitle">'
        'Track your activities, behavioral goals and mood progress.'
        '</p>',
        unsafe_allow_html=True,
    )

    user_id = UUID(st.session_state.user_id)

    try:
        # Fetch all dashboard data for the current user.
        with SessionLocal() as db:
            activities = list_activities(
                db=db,
                user_id=user_id,
            )

            goals = list_goals(
                db=db,
                user_id=user_id,
            )

            mood_entries = list_mood_entries(
                db=db,
                user_id=user_id,
            )

        # ==================================================
        # DASHBOARD DATA ENTRY AND UPDATES
        # ==================================================

        st.header("➕ Update Your Personal Memory")

        # ---------- Mood entry ----------
        with st.expander("😊 Record Today's Mood", expanded=False):
            with st.form("add_mood_entry_form"):
                mood_rating = st.slider(
                    "How is your mood today?",
                    min_value=1,
                    max_value=10,
                    value=5,
                )
                mood_context = st.text_area(
                    "What influenced your mood? (Optional)",
                    placeholder="Describe how you are feeling...",
                )

                save_mood = st.form_submit_button("Save Mood")

                if save_mood:
                    try:
                        data = MoodEntryCreate(
                            mood_rating=mood_rating,
                            context=mood_context.strip() or None,
                            recorded_at=datetime.now().astimezone(),
                        )
                        with SessionLocal() as db:
                            create_mood_entry(db, user_id, data)

                        st.success("Mood entry saved successfully.")
                        st.rerun()

                    except (SQLAlchemyError, ValueError) as exc:
                        st.error(f"Unable to save mood entry: {exc}")

        # ---------- Goal creation ----------
        with st.expander("🎯 Create a Behavioral Goal", expanded=False):
            with st.form("create_goal_form"):
                goal_description = st.text_input(
                    "Goal description",
                    placeholder="Example: Take a 20-minute walk daily",
                )
                goal_category = st.text_input(
                    "Category (Optional)",
                    placeholder="Health, Social, Personal...",
                )

                save_goal = st.form_submit_button("Create Goal")

                if save_goal:
                    if not goal_description.strip():
                        st.warning("Please enter a goal description.")
                    else:
                        try:
                            data = GoalCreate(
                                goal_description=goal_description.strip(),
                                category=goal_category.strip() or None,
                            )
                            with SessionLocal() as db:
                                create_goal(db, user_id, data)

                            st.success("Goal created successfully.")
                            st.rerun()

                        except (SQLAlchemyError, ValueError) as exc:
                            st.error(f"Unable to create goal: {exc}")

        # ---------- Activity creation ----------
        with st.expander("📅 Plan a New Activity", expanded=False):
            with st.form("create_activity_form"):
                activity_name = st.text_input(
                    "Activity name",
                    placeholder="Example: Morning walk",
                )
                activity_category = st.text_input(
                    "Category (Optional)",
                    placeholder="Exercise, Social, Hobby...",
                )

                activity_date = st.date_input(
                    "Planned date",
                    value=date.today(),
                )
                activity_time = st.time_input(
                    "Planned time",
                    value=time(9, 0),
                )
                duration = st.number_input(
                    "Duration (minutes)",
                    min_value=1,
                    max_value=1440,
                    value=30,
                )
                activity_notes = st.text_area("Notes (Optional)")

                save_activity = st.form_submit_button("Save Activity")

                if save_activity:
                    if not activity_name.strip():
                        st.warning("Please enter an activity name.")
                    else:
                        try:
                            planned_at = datetime.combine(
                                activity_date,
                                activity_time,
                            ).astimezone()

                            data = ActivityCreate(
                                activity_name=activity_name.strip(),
                                category=activity_category.strip() or None,
                                planned_datetime=planned_at,
                                duration_minutes=int(duration),
                                notes=activity_notes.strip() or None,
                            )

                            with SessionLocal() as db:
                                create_activity(db, user_id, data)

                            st.success("Activity saved successfully.")
                            st.rerun()

                        except (SQLAlchemyError, ValueError) as exc:
                            st.error(f"Unable to save activity: {exc}")

        # ---------- Activity status update ----------
        if activities:
            with st.expander("🔄 Update Activity Status", expanded=False):
                with st.form("update_activity_status_form"):
                    selected_activity = st.selectbox(
                        "Select activity",
                        options=activities,
                        format_func=lambda item: (
                            f"{item.activity_name} "
                            f"({item.status})"
                        ),
                    )

                    activity_status = st.selectbox(
                        "New status",
                        options=[
                            "planned",
                            "completed",
                            "skipped",
                            "cancelled",
                        ],
                        index=[
                            "planned",
                            "completed",
                            "skipped",
                            "cancelled",
                        ].index(selected_activity.status),
                    )

                    update_activity_button = st.form_submit_button(
                        "Update Activity"
                    )

                    if update_activity_button:
                        try:
                            completed_at = (
                                datetime.now().astimezone()
                                if activity_status == "completed"
                                else None
                            )

                            data = ActivityUpdate(
                                status=activity_status,
                                completed_at=completed_at,
                            )

                            with SessionLocal() as db:
                                update_activity(
                                    db,
                                    user_id,
                                    selected_activity.activity_id,
                                    data,
                                )

                            st.success("Activity status updated.")
                            st.rerun()

                        except (SQLAlchemyError, ValueError) as exc:
                            st.error(f"Unable to update activity: {exc}")

        # ---------- Goal status update ----------
        if goals:
            with st.expander("🎯 Update Goal Status", expanded=False):
                with st.form("update_goal_status_form"):
                    selected_goal = st.selectbox(
                        "Select goal",
                        options=goals,
                        format_func=lambda item: (
                            f"{item.goal_description} ({item.status})"
                        ),
                    )

                    goal_status = st.selectbox(
                        "New status",
                        options=[
                            "active",
                            "completed",
                            "paused",
                            "cancelled",
                        ],
                        index=[
                            "active",
                            "completed",
                            "paused",
                            "cancelled",
                        ].index(selected_goal.status),
                    )

                    update_goal_button = st.form_submit_button(
                        "Update Goal"
                    )

                    if update_goal_button:
                        try:
                            data = GoalUpdate(status=goal_status)

                            with SessionLocal() as db:
                                update_goal(
                                    db,
                                    user_id,
                                    selected_goal.goal_id,
                                    data,
                                )

                            st.success("Goal status updated.")
                            st.rerun()

                        except (SQLAlchemyError, ValueError) as exc:
                            st.error(f"Unable to update goal: {exc}")

        st.divider()

        # ==================================================
        # 1. ACTIVITY TRACKER
        # ==================================================

        st.header("📅 Activity Tracker")

        total_activities = len(activities)

        planned_activities = [
            item for item in activities
            if item.status == "planned"
        ]

        completed_activities = [
            item for item in activities
            if item.status == "completed"
        ]

        skipped_activities = [
            item for item in activities
            if item.status == "skipped"
        ]

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Activities",
            total_activities,
        )

        col2.metric(
            "Planned",
            len(planned_activities),
        )

        col3.metric(
            "Completed",
            len(completed_activities),
        )

        col4.metric(
            "Skipped",
            len(skipped_activities),
        )

        st.subheader("📝 Planned Activities")

        if planned_activities:

            sorted_activities = sorted(
                planned_activities,
                key=lambda item: (
                    item.planned_datetime is None,
                    item.planned_datetime.isoformat()
                    if item.planned_datetime
                    else "",
                ),
            )

            for activity in sorted_activities:

                with st.container(border=True):

                    st.markdown(
                        f"**{activity.activity_name.title()}**"
                    )

                    col1, col2 = st.columns(2)

                    if activity.planned_datetime:

                        col1.write(
                            "📅 "
                            + activity.planned_datetime.strftime(
                                "%d %b %Y"
                            )
                        )

                        activity_time = (
                            activity.planned_datetime
                            .time()
                            .replace(tzinfo=None)
                        )

                        if activity_time.hour == 0 and activity_time.minute == 0:
                            col2.write("🕒 Time not specified")
                        else:
                            col2.write(
                                "🕒 "
                                + activity.planned_datetime.strftime(
                                    "%I:%M %p"
                                )
                            )

                    else:
                        col1.write("📅 Date not specified")
                        col2.write("🕒 Time not specified")

                    if activity.duration_minutes:
                        st.caption(
                            f"Duration: "
                            f"{activity.duration_minutes} minutes"
                        )

                    if activity.category:
                        st.caption(
                            f"Category: {activity.category}"
                        )

                    st.caption(
                        f"Status: {activity.status.title()}"
                    )

        else:
            st.info("No planned activities yet.")

        st.divider()

        st.subheader("✅ Completed Activities")

        if completed_activities:

            for activity in completed_activities:

                with st.container(border=True):

                    st.markdown(
                        f"**{activity.activity_name.title()}**"
                    )

                    if activity.completed_at:
                        st.caption(
                            "Completed: "
                            + activity.completed_at.strftime(
                                "%d %b %Y, %I:%M %p"
                            )
                        )

        else:
            st.info("No completed activities yet.")

        # ==================================================
        # 2. GOAL TRACKER
        # ==================================================

        st.divider()

        st.header("🎯 Behavioral Goals")

        active_goals = [
            goal for goal in goals
            if goal.status == "active"
        ]

        completed_goals = [
            goal for goal in goals
            if goal.status == "completed"
        ]

        paused_goals = [
            goal for goal in goals
            if goal.status == "paused"
        ]

        cancelled_goals = [
            goal for goal in goals
            if goal.status == "cancelled"
        ]

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Goals", len(goals))
        col2.metric("Active", len(active_goals))
        col3.metric("Completed", len(completed_goals))
        col4.metric("Paused", len(paused_goals))

        st.subheader("🎯 Active Goals")

        if active_goals:

            for goal in active_goals:

                with st.container(border=True):

                    st.markdown(
                        f"**{goal.goal_description}**"
                    )

                    if goal.category:
                        st.caption(
                            f"Category: {goal.category}"
                        )

                    st.caption(
                        f"Status: {goal.status.title()}"
                    )

        else:
            st.info("No active goals yet.")

        with st.expander("View completed and other goals"):

            if completed_goals:
                st.markdown("**Completed Goals**")

                for goal in completed_goals:
                    st.success(goal.goal_description)

            if paused_goals:
                st.markdown("**Paused Goals**")

                for goal in paused_goals:
                    st.warning(goal.goal_description)

            if cancelled_goals:
                st.markdown("**Cancelled Goals**")

                for goal in cancelled_goals:
                    st.write(goal.goal_description)

            if not completed_goals and not paused_goals and not cancelled_goals:
                st.info("No other goals recorded.")

        # ==================================================
        # 3. MOOD TRACKING
        # ==================================================

        st.divider()

        st.header("😊 Mood Tracking")

        if mood_entries:

            sorted_moods = sorted(
                mood_entries,
                key=lambda item: item.recorded_at,
            )

            mood_values = [
                item.mood_rating
                for item in sorted_moods
            ]

            average_mood = sum(mood_values) / len(mood_values)

            latest_mood = sorted_moods[-1]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Mood Entries",
                len(mood_entries),
            )

            col2.metric(
                "Average Mood",
                f"{average_mood:.1f}/10",
            )

            col3.metric(
                "Latest Mood",
                f"{latest_mood.mood_rating}/10",
            )

            st.subheader("📈 Mood History")

            mood_data = pd.DataFrame(
                [
                    {
                        "Recorded At": item.recorded_at,
                        "Mood Rating": item.mood_rating,
                    }
                    for item in sorted_moods
                ]
            )

            mood_data = mood_data.set_index("Recorded At")

            st.line_chart(
    mood_data,
    y="Mood Rating",
)

            st.caption(
                "Mood ratings range from 1 (lowest) to 10 (highest)."
            )

            st.subheader("Recent Mood Entries")

            for entry in reversed(sorted_moods[-10:]):

                with st.container(border=True):

                    col1, col2 = st.columns(2)

                    col1.write(
                        "😊 Mood: "
                        f"**{entry.mood_rating}/10**"
                    )

                    col2.write(
                        entry.recorded_at.strftime(
                            "%d %b %Y, %I:%M %p"
                        )
                    )

                    if entry.context:
                        st.caption(
                            f"Context: {entry.context}"
                        )

        else:
            st.info(
                "No mood entries recorded yet. "
                "Mood history will appear here when available."
            )

        st.divider()

        st.caption(
            "Your dashboard displays information stored "
            "in your personal memory database."
        )

    except SQLAlchemyError:
        st.error(
            "Unable to load dashboard data. "
            "Please check the database connection."
        )

    except Exception as exc:
        st.error(
            "An unexpected error occurred while loading "
            "the dashboard."
        )
        st.exception(exc)

def render_app():
    st.set_page_config(
        page_title="BA Companion",
        page_icon="🌱",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    initialize_session()
    apply_custom_styles()

    try:
        user_id = verify_development_user()
        st.session_state.user_id = str(user_id)

    except (ValueError, SQLAlchemyError) as exc:
        st.error("Unable to initialize the application.")
        st.caption(str(exc))
        st.stop()

    selected_page = render_sidebar()

    if selected_page == "Chat":
        render_chat_page()

    elif selected_page == "Memory Dashboard":
        render_memory_dashboard()
