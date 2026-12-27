# BA Companion – Behavioral Activation Therapy Chatbot

BA Companion is an AI-powered educational chatbot designed to support Behavioral Activation (BA) through supportive conversations, activity planning, mood tracking, and evidence-based information.

## Features

- Supportive conversations using a locally running LLM.
- Behavioral Activation knowledge retrieval using RAG.
- User preferences, goals, and activity tracking.
- Conversation history and semantic memory retrieval.
- Mood recording and activity planning.
- Crisis detection and safety guardrails.
- Prompt injection protection.
- User-level data isolation.

## System Architecture

```text
                    USER
                     |
                     v
              STREAMLIT UI
                     |
                     v
                CHAT SERVICE
                     |
          +----------+----------+
          |          |          |
          v          v          v
     BA KNOWLEDGE  USER FACTS  CONVERSATION
         RAG        DATABASE     MEMORY RAG
          |          |          |
          v          v          v
      ChromaDB   PostgreSQL   ChromaDB
          |          |          |
          +----------+----------+
                     |
                     v
               PROMPT BUILDER
                     |
                     v
                SAFETY CHECKS
                     |
                     v
                OLLAMA LLM
                  Qwen3 4B
                     |
                     v
              OUTPUT SAFETY
                     |
                     v
                   USER
```

## Three Independent Memory Systems

### 1. BA Knowledge RAG

- Retrieves information from the collected Behavioral Activation reference documents.
- Uses document chunking, embeddings, and vector similarity search.
- Provides relevant information with source references.

### 2. User Facts Database

- Stores user preferences, goals, activities, and mood entries.
- Uses PostgreSQL and SQLAlchemy.
- Supports user-specific data retrieval and management.

### 3. Conversation Memory RAG

- Stores previous conversations and messages.
- Generates embeddings for semantic retrieval.
- Uses user-level isolation.
- Supports conversation history, deletion, and index recovery.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| User Interface | Streamlit |
| Language Model | Qwen3 4B |
| Local LLM Runtime | Ollama |
| Knowledge Retrieval | RAG |
| Embedding Model | BAAI/bge-small-en-v1.5 |
| Vector Database | ChromaDB |
| Relational Database | PostgreSQL |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Testing | Pytest |

## Project Structure

```text
Therapy_Chatbot/
├── app/
│   ├── core/
│   ├── database/
│   ├── guardrails/
│   ├── rag/
│   ├── schemas/
│   ├── services/
│   └── ui/
├── data/
│   ├── documents/
│   └── processed/
├── scripts/
├── tests/
├── .env.example
├── .gitignore
├── main.py
├── requirements.txt
└── README.md
```

## Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/prabhanjaningle/Therapy_Chatbot.git
cd Therapy_Chatbot
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Configure the required PostgreSQL and Ollama settings in `.env`.

### 5. Download the language model

```bash
ollama pull qwen3:4b
```

Ensure PostgreSQL and Ollama are running before starting the application.

### 6. Start the application

```bash
streamlit run main.py
```

## Testing

Run the automated test suite:

```bash
python -m pytest -v
```

## Safety and Limitations

- Includes crisis-related input detection and appropriate safety responses.
- Includes output safety checks and prompt injection protection.
- Designed as an educational and self-management support prototype.
- Does not provide clinical diagnosis, medication advice, or emergency services.
- This project is not a substitute for qualified mental health care.

## Project Status

The project includes three independent memory systems, RAG-based retrieval, chat orchestration, safety guardrails, and a Streamlit interface.

## User Creation and Configuration

BA Companion uses PostgreSQL to store user information. Each user is identified by a unique UUID.

### 1. Create a New User

Activate the project virtual environment and run the following command from the project root directory:

```bash
python - <<'PY'
import uuid
from app.database.db import SessionLocal
from app.database.models import User

new_user_id = uuid.uuid4()

with SessionLocal() as db:
    user = User(user_id=new_user_id)
    db.add(user)
    db.commit()

print("\nUser created successfully!")
print("USER ID:", new_user_id)
PY
```

After execution, a new user will be created in the PostgreSQL database, and a unique User ID will be displayed.

### 2. Configure the Active User

Open the `.env` file in the project root directory:

```bash
nano .env
```

Update the `DEV_USER_ID` variable with the UUID of the user you want to use:

```env
DEV_USER_ID=your-user-uuid-here
```

Replace `your-user-uuid-here` with the actual UUID generated during user creation.

**Important:** To switch to another user, change `DEV_USER_ID` in `.env` to that user's UUID and restart the application.

### 3. Run the Application

```bash
streamlit run main.py
```

Each user should have a separate UUID to maintain user-level data isolation.

**Privacy Note:** The `.env` file and locally generated user records must not be committed to the public GitHub repository.

## Author

Prabhanjan Ingle