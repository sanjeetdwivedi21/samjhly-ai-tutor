# 🎓 SAMJHLY — Your Personal AI Study Tutor

### Don't just read. Understand.

**SAMJHLY** is an AI-powered learning and understanding platform that transforms study materials into personalized learning experiences. Upload a PDF or paste your notes, explore automatically identified topics, answer understanding-based questions, and receive evidence-backed feedback grounded in your own study material.

🔗 **Live Application:** [SAMJHLY](https://samjhly-ai-tutor.vercel.app/)
📦 **GitHub Repository:** [sanjeetdwivedi21/samjhly-ai-tutor](https://github.com/sanjeetdwivedi21/samjhly-ai-tutor)

---

## 📌 Table of Contents

- [Overview](#-overview)
- [The Problem](#-the-problem)
- [Our Solution](#-our-solution)
- [Key Features](#-key-features)
- [How It Works](#-how-it-works)
- [Technology Stack](#-technology-stack)
- [System Architecture](#-system-architecture)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [Environment Variables](#-environment-variables)
- [API Overview](#-api-overview)
- [Learning & Evaluation Logic](#-learning--evaluation-logic)
- [Deployment](#-deployment)
- [Current Limitations](#-current-limitations)
- [Future Improvements](#-future-improvements)
- [Contributing](#-contributing)
- [Author](#-author)

---

## 🚀 Overview

Traditional studying often focuses on reading and memorizing information rather than understanding it.

SAMJHLY takes a different approach.

It turns a student's own learning material into an interactive AI tutor that:

- Identifies topics from uploaded study material.
- Generates questions to test actual understanding.
- Evaluates descriptive answers against source content.
- Provides supporting quotations and page references.
- Identifies learning gaps and weak topics.
- Recommends focused practice based on performance.
- Supports English and Hindi learning experiences.

The goal is simple: help students move from passive reading to active understanding.

## ❗ The Problem

Students frequently face challenges such as:

- Reading large study materials without knowing what they have actually understood.
- Not knowing which topics need more attention.
- Practicing generic questions unrelated to their actual syllabus.
- Receiving scores without meaningful explanations.
- Finding it difficult to verify whether an answer is supported by the source material.

## 💡 Our Solution

SAMJHLY connects learning, assessment, and improvement in one workflow.

Instead of simply generating generic answers, it uses uploaded material as the knowledge source for topic discovery, question generation, answer evaluation, and evidence-based feedback.

Its evaluation system can distinguish between covered, partially covered, and unsupported content.

---

## ✨ Key Features

### 📄 1. Study Material Upload

- Upload PDF study materials.
- Paste notes directly into the platform.
- Background document processing.
- Track document processing status.

### 🧠 2. Automatic Topic Discovery

- Extract meaningful topics from uploaded material.
- Organize learning around the actual document content.
- Generate and retrieve saved topics.

### 📝 3. AI-Powered Question Generation

- Generate understanding-based questions.
- Select difficulty levels.
- Choose the number of questions.
- Generate questions in English or Hindi.

### 🎯 4. Descriptive Answer Evaluation

- Evaluate answers written in the student's own words.
- Compare answers against relevant source material.
- Provide verdicts, scores, and feedback.
- Support insufficient-evidence cases instead of assigning misleading zero scores.

### 🔎 5. Evidence-Based Feedback

- Show supporting quotations from the uploaded material.
- Include page references for evidence.
- Help students understand why an answer was accepted or needs improvement.

### 📊 6. Learning Progress Tracking

- Track scored attempts.
- Monitor topic-level performance.
- Identify learning gaps.
- Display developing and strong topics.

### 🔁 7. Weak Topic Practice

- Identify topics requiring more attention.
- Recommend focused practice.
- Adjust question difficulty based on performance.
- Compare learning progress through practice attempts.

### 💬 8. AI Study Assistant

- Ask questions about uploaded material.
- Distinguish covered, partially covered, and unsupported topics.
- Avoid presenting unsupported material as if it came from the uploaded document.

### 🌐 9. Bilingual Interface

- English and Hindi interface.
- Language selection for learning and question generation.

---

## 🔄 How It Works

```mermaid
flowchart TD
    A[Student] --> B[Upload PDF or Paste Notes]
    B --> C[Document Processing]
    C --> D[Topic Extraction]
    D --> E[Question Generation]
    E --> F[Student Answers]
    F --> G[AI Answer Evaluation]
    G --> H[Evidence and Feedback]
    H --> I[Progress Tracking]
    I --> J[Weak Topic Identification]
    J --> K[Focused Practice]
    K --> F
```

### Learning Workflow

1. **Upload:** Student uploads a PDF or pastes study notes.
2. **Process:** Backend extracts and processes document content.
3. **Discover:** SAMJHLY identifies relevant topics.
4. **Practice:** AI generates questions based on selected topics.
5. **Evaluate:** Student submits descriptive answers.
6. **Feedback:** The system provides evaluation with supporting evidence.
7. **Improve:** Learning progress and weak topics guide further practice.

---

## 🛠️ Technology Stack

| Layer            | Technologies                 |
| ---------------- | ---------------------------- |
| Frontend         | React 19, TypeScript, Vite 8 |
| Styling          | Tailwind CSS v4              |
| Routing          | React Router                 |
| HTTP Client      | Axios                        |
| Icons            | Lucide React                 |
| Backend          | Python 3.14, FastAPI         |
| Validation       | Pydantic                     |
| Database         | PostgreSQL                   |
| Vector Search    | pgvector                     |
| ORM              | SQLAlchemy                   |
| PDF Processing   | PyMuPDF                      |
| AI Integration   | NVIDIA API, OpenAI SDK       |
| Embeddings       | NVIDIA Embedding API         |
| Deployment       | Vercel, Render               |
| Database Hosting | Supabase                     |

### AI Models

The backend configuration includes:

- **Chat Model:** NVIDIA Nemotron 3.5 Bolt E4B (configurable).
- **Embedding Model:** NVIDIA Llama 3.2 NV-EmbedQA 1B.
- **Alternative Chat Provider:** Gemini (configuration supported).

The embedding provider remains NVIDIA even when the chat provider is changed.

---

## 🏗️ System Architecture

SAMJHLY follows a frontend-backend architecture.

| Component       | Responsibility                                   |
| --------------- | ------------------------------------------------ |
| React Frontend  | User interface and learning workflow             |
| FastAPI Backend | API endpoints and application logic              |
| AI Services     | Question generation, evaluation and AI responses |
| PostgreSQL      | Persistent application data                      |
| pgvector        | Vector embedding storage and retrieval           |
| NVIDIA API      | AI inference and embeddings                      |

### Architecture Overview

```mermaid
flowchart TB
    U[Student] --> FE[React + Vite Frontend]
    FE --> API[FastAPI Backend]
    API --> DOC[Document Processing]
    API --> AI[AI Services]
    API --> DB[(PostgreSQL + pgvector)]
    DOC --> DB
    AI --> NVIDIA[NVIDIA AI API]
    AI --> DB
    DB --> API
    API --> FE
```

---

## 📁 Project Structure

```text
samjhly-ai-tutor/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── health.py
│   │   │   │   ├── documents.py
│   │   │   │   ├── topics.py
│   │   │   │   ├── ask.py
│   │   │   │   ├── learning.py
│   │   │   │   └── progress.py
│   │   │   └── deps.py
│   │   │
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   │       └── ai/
│   │
│   ├── sql/
│   ├── scripts/
│   ├── tests/
│   ├── .env.example
│   ├── requirements.txt
│   └── app/main.py
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── i18n/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── types/
│   │   ├── App.tsx
│   │   └── main.tsx
│   │
│   ├── .env.example
│   └── package.json
│
├── docs/
├── .gitignore
├── HANDOFF.md
├── PROJECT_WORKBOOK.md
└── README.md
```

---

## ⚙️ Getting Started

### Prerequisites

Install the following:

- Python 3.14
- Node.js and npm
- Git
- PostgreSQL database with pgvector support
- NVIDIA API key
- Supabase project or compatible PostgreSQL database

### 1. Clone the Repository

```bash
git clone https://github.com/sanjeetdwivedi21/samjhly-ai-tutor.git

cd samjhly-ai-tutor
```

### 2. Backend Setup

```bash
cd backend

python -m venv .venv
```

Activate the environment.

**Windows PowerShell:**

```powershell
..\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create your environment file:

```powershell
Copy-Item .env.example .env
```

Configure your environment variables before starting the backend.

Run the FastAPI server from the backend directory:

```bash
uvicorn app.main:app --reload --port 8000
```

Backend API:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Create the environment file:

```powershell
Copy-Item .env.example .env
```

Configure the backend URL:

```env
VITE_API_BASE_URL=http://localhost:8000
```

Start the frontend:

```bash
npm run dev
```

Frontend development server:

```text
http://localhost:5173
```

### 4. Production Build

```bash
npm run build
```

---

## 🔐 Environment Variables

### Backend

Create `backend/.env`:

| Variable             | Description                  |
| -------------------- | ---------------------------- |
| ENVIRONMENT          | Application environment      |
| ALLOWED_ORIGINS      | Allowed frontend origins     |
| MAX_UPLOAD_MB        | Maximum upload size          |
| NVIDIA_API_KEY       | NVIDIA API authentication    |
| NVIDIA_BASE_URL      | NVIDIA API endpoint          |
| NVIDIA_LLM_MODEL     | Chat model identifier        |
| NVIDIA_EMBED_MODEL   | Embedding model identifier   |
| EMBED_DIM            | Embedding dimensions         |
| SIMILARITY_STRONG    | Strong similarity threshold  |
| SIMILARITY_WEAK      | Weak similarity threshold    |
| DATABASE_URL         | PostgreSQL connection string |
| SUPABASE_URL         | Supabase project URL         |
| SUPABASE_SERVICE_KEY | Supabase service key         |
| SUPABASE_BUCKET      | Document storage bucket      |
| CHAT_PROVIDER        | Chat provider selection      |
| GEMINI_API_KEY       | Gemini API key (optional)    |
| GEMINI_MODEL         | Gemini model identifier      |

Example:

```env
ENVIRONMENT=development
ALLOWED_ORIGINS=http://localhost:5173
MAX_UPLOAD_MB=20

NVIDIA_API_KEY=your_nvidia_api_key
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_LLM_MODEL=nvidia/nemotron-3.5-bolt-e4b
NVIDIA_EMBED_MODEL=nvidia/llama-3.2-nv-embedqa-1b-v2
EMBED_DIM=1024

DATABASE_URL=your_postgresql_connection_string

CHAT_PROVIDER=nvidia
```

### Frontend

Create `frontend/.env`:

```env
VITE_API_BASE_URL=http://localhost:8000
```

**Security:** Never commit `.env` files, database passwords, service keys, or API credentials to GitHub.

---

## 🔌 API Overview

All endpoints are served by the FastAPI backend.

| Method | Endpoint                          | Description                        |
| ------ | --------------------------------- | ---------------------------------- |
| GET    | `/health`                         | Backend health check               |
| POST   | `/api/documents/upload`           | Upload a PDF                       |
| POST   | `/api/documents/text`             | Submit pasted notes                |
| GET    | `/api/documents`                  | List session documents             |
| GET    | `/api/documents/{id}`             | Retrieve document details          |
| POST   | `/api/documents/{id}/reprocess`   | Reprocess a document               |
| DELETE | `/api/documents/{id}`             | Delete a document                  |
| GET    | `/api/documents/{id}/topics`      | Retrieve saved topics              |
| POST   | `/api/documents/{id}/topics`      | Generate or retrieve topics        |
| POST   | `/api/ask`                        | Ask questions about study material |
| POST   | `/api/questions/generate`         | Generate learning questions        |
| POST   | `/api/answers/evaluate`           | Evaluate descriptive answers       |
| GET    | `/api/documents/{id}/progress`    | Retrieve learning progress         |
| GET    | `/api/documents/{id}/weak-topics` | Retrieve weak topics               |
| POST   | `/api/practice/weak-topic`        | Generate focused practice          |

Most API requests require the `X-Session-Id` header. The health endpoint is an exception.

API documentation is available at `/docs` when the backend is running.

---

## 🧠 Learning & Evaluation Logic

SAMJHLY is designed around understanding rather than simple answer matching.

### Evidence-Based Evaluation

The evaluation system checks submitted answers against relevant content retrieved from the uploaded study material.

It can return:

- Verdict and score.
- Supporting evaluation points.
- Source quotations and page references.
- Confidence information.
- Insufficient-evidence outcomes.

### Topic Progress Classification

Progress is calculated using scored attempts and weighted historical performance.

The current implementation distinguishes:

- **Provisional:** Not enough scored attempts to reliably classify a topic.
- **Weak:** Weighted score below 50.
- **Developing:** Weighted score from 50 to below 75.
- **Strong:** Weighted score of 75 or above.

### Adaptive Practice

Practice recommendations use previous performance to determine question difficulty and focus on learning gaps.

---

## 🌍 Deployment

The project uses separate deployment services.

| Component | Platform            |
| --------- | ------------------- |
| Frontend  | Vercel              |
| Backend   | Render              |
| Database  | Supabase PostgreSQL |

### Frontend Deployment

- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Environment variable: `VITE_API_BASE_URL`

### Backend Deployment

- Root directory: `backend`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Configure database, AI provider, and CORS environment variables.

Ensure that the production frontend origin is included in the backend's allowed origins.

---

## ⚠️ Current Limitations

- Webpage URL ingestion is not implemented yet.
- Authentication is not implemented; the application uses anonymous session IDs.
- AI response quality depends on the configured provider and uploaded material.
- Similarity thresholds require continued validation against real study documents.
- Hindi response quality and edge-case evaluation require further testing.

---

## 🔮 Future Improvements

- Webpage URL ingestion.
- More AI model providers.
- Improved multilingual question generation and evaluation.
- Stronger retrieval and evidence verification.
- More comprehensive learning analytics.
- Improved document processing and evaluation reliability.
- Additional automated integration and performance tests.

---

## 🤝 Contributing

Contributions, suggestions, and feedback are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Test your implementation.
5. Submit a Pull Request.

```bash
git checkout -b feature/your-feature
git commit -m "Add: your feature"
git push origin feature/your-feature
```

---

## 👨‍💻 Author

**Sanjeet Dwivedi**

- GitHub: [@sanjeetdwivedi21](https://github.com/sanjeetdwivedi21)
- Project: [SAMJHLY](https://github.com/sanjeetdwivedi21/samjhly-ai-tutor)

---

## 📜 License

License information has not yet been specified. Please check the repository for licensing updates.

---

\<p align="center">   \<strong>SAMJHLY — Don't just read. Understand.\</strong>   \<br/>   Turning study material into meaningful learning. \</p>
