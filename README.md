# madaar_project — Mini RAG (Django + WebSocket Streaming)

This repository implements a **mini RAG system** with **authenticated WebSocket streaming** in Django.

## Features
- **Authentication (JWT)**: login endpoint returns access/refresh tokens.
- **PDF Upload & Indexing**: upload PDF → extract text → chunk → embed via Ollama → store in FAISS (per-user).
- **Retrieval (RAG)**: question → embed → top-k chunks from FAISS.
- **WebSocket Chat (Streaming)**: authenticated WS only; streams response in chunks.
- **No hallucination**: the assistant answers **only using text present verbatim in retrieved context**; otherwise replies:
  - English: `I don't know.`
  - Arabic: `مش عارف.`

## Tech Stack
- Django + DRF
- djangorestframework-simplejwt (JWT)
- Django Channels + Redis
- Ollama (Embeddings + LLM)
- FAISS (vector store)

## Requirements
- Python 3.11+ (Linux recommended)
- Redis
- Ollama

### Redis (Ubuntu)
```bash
sudo apt update
sudo apt install redis-server
redis-server
```

### Ollama
Install Ollama, then:
```bash
ollama serve
ollama pull nomic-embed-text
ollama pull llama3.2:1b
```

## Setup
### 1) Create virtual environment
> On Ubuntu/Debian, if you see `externally-managed-environment`, install venv tools first:
```bash
sudo apt update
sudo apt install -y python3-venv python3-full
```

Then:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2) Environment variables
Create `.env` from `.env.example`:
```bash
cp .env.example .env
```

### 3) Migrate DB
```bash
python manage.py migrate
```

### 4) Create demo user (requested)
Creates a normal user:
- username: `madaar`
- password: `madaar1234`

```bash
python manage.py shell -c "from django.contrib.auth import get_user_model; User=get_user_model(); User.objects.filter(username='madaar').delete(); User.objects.create_user('madaar', password='madaar1234'); print('created madaar')"
```

### 5) Run
```bash
python manage.py runserver
```

Pages:
- `/` login
- `/upload/` upload PDF
- `/chat/` chat UI

## API (v1)
### Login (JWT)
`POST /api/v1/auth/login/`

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login/   -H "Content-Type: application/json"   -d '{"username":"madaar","password":"madaar1234"}'
```

### Upload PDF + Indexing
`POST /api/v1/pdf/upload/` (JWT required)

```bash
ACCESS="<paste_access_token_here>"
curl -s -X POST http://127.0.0.1:8000/api/v1/pdf/upload/   -H "Authorization: Bearer $ACCESS"   -F "file=@/path/to/document.pdf"
```

Vector store files:
- `data/user_<id>/index.faiss`
- `data/user_<id>/chunks.json`

## WebSocket (Streaming)
Connect (JWT in query string):
```
ws://127.0.0.1:8000/ws/chat/?token=<ACCESS_TOKEN>
```

Client → server:
```json
{"query":"What is the company name?"}
```

Server frames:
- `{"type":"start"}`
- `{"type":"token","token":"...","value":"..."}`
- `{"type":"done"}`
- or `{"type":"error",...}`

## Delivery (GitHub)
### Before pushing
Do **NOT** commit:
- `.env`
- `.venv/`
- `data/`
- `db.sqlite3`
- logs (`logging`, `*.log`)

### Create repo + push
```bash
git init
git add .
git commit -m "Initial commit: mini RAG with WS streaming"
git branch -M main
git remote add origin <YOUR_GITHUB_REPO_URL>
git push -u origin main
```

Then grant the reviewer **full access** (GitHub repo Settings → Collaborators / Manage access).
