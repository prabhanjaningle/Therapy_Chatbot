# Behavioral Activation Therapy Chatbot

An AI-powered chatbot designed to support users with Behavioral Activation (BA) through supportive conversations, activity planning, and guided engagement.

## 1. Project Overview

The application uses a locally hosted Large Language Model (LLM) to generate conversational responses.

The project is designed to support:
- Supportive and empathetic conversations.
- Behavioral Activation concepts.
- Activity planning and reflection.
- Conversation history and user context.
- Retrieval-Augmented Generation (RAG) for relevant knowledge.

This chatbot is an educational and supportive tool, not a replacement for professional mental healthcare.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| User Interface | Streamlit |
| LLM Runtime | Ollama |
| Language Model | Qwen3 4B |
| Embeddings | Sentence Transformers |
| Vector Database | ChromaDB |
| Relational Database | SQLite / SQLAlchemy |
| Document Processing | PyMuPDF |
| Testing | Pytest |

## 3. Project Structure

```text
Therapy_Chatbot/
├── app/
│   ├── core/
│   │   ├── config.py
│   │   └── prompts.py
│   ├── services/
│   │   ├── chat_service.py
│   │   └── llm_service.py
│   ├── database/
│   ├── rag/
│   ├── guardrails/
│   └── ui/
├── data/
│   ├── documents/
│   └── processed/
├── tests/
├── scripts/
├── docs/
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 4. Prerequisites

- Ubuntu Linux
- Python 3.12
- Git
- Ollama

## 5. Installation

Clone the repository:

```bash
git clone <YOUR_REPOSITORY_URL>
cd Therapy_Chatbot
```

Create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure environment variables:

```bash
cp .env.example .env
```

## 6. Ollama Configuration

Install Ollama and download the Qwen3 4B model:

```bash
ollama pull qwen3:4b
```

Start the Ollama service:

```bash
ollama serve
```

If Ollama is already running as a system service, you do not need to start it manually.

Verify the downloaded model:

```bash
ollama list
```

## 7. Environment Variables

The application uses the following configuration:

| Variable | Description | Default |
|---|---|---|
| OLLAMA_BASE_URL | Local Ollama API address | http://localhost:11434 |
| OLLAMA_MODEL | Model used by the chatbot | qwen3:4b |
| OLLAMA_TIMEOUT | Request timeout in seconds | 120 |

## 8. Running Tests

Run the LLM integration tests:

```bash
python -m pytest -v tests/test_llm.py
```

## 9. Current Implementation Status

- [x] Project environment setup
- [x] Ollama installation
- [x] Qwen3 4B model download
- [x] Centralized environment configuration
- [x] Python Ollama integration
- [x] LLM response generation
- [x] Basic automated LLM tests
- [ ] Behavioral Activation knowledge integration
- [ ] Conversation memory
- [ ] User facts storage
- [ ] Safety guardrails
- [ ] Chat interface integration
- [ ] End-to-end testing

## 10. Important Notice

This chatbot is intended for educational and supportive purposes. It does not diagnose medical conditions, prescribe medication, or replace qualified mental health professionals.
