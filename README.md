# CampusAI: Production-Grade Agentic College Assistant
> Inspired by Campx Medha. Built with Next.js, FastAPI, Google Vertex AI (Gemini), Cloud Translation, Ollama, LangGraph, and Cloud SQL PostgreSQL pgvector.

[![Architecture diagram of shakeer7/campusai](architecture-diagram.png)](https://gitdiagram.com/shakeer7/campusai?utm_source=readme&utm_medium=picture)

[![CI/CD Deployment](https://github.com/shakeer7/campusai/actions/workflows/deploy-gcp.yml/badge.svg)](https://github.com/shakeer7/campusai/actions/workflows/deploy-gcp.yml)

CampusAI is a production-grade, secure, multilingual AI assistant for college management. Designed around a synthetic **Chaitanya Bharathi Institute of Technology (CBIT)** environment, it empowers students, faculty, and administrators with academic records retrieval, 75% attendance calculations, syllabus RAG search, voice interaction, and agentic workflows.

---

## 🚀 Key Capabilities

- 🎓 **Student Experience**: Attendance analytics, 75% consecutive class calculator, interactive weekly timetables, semester grades & SGPA/CGPA breakdown, ERP fee tracking, and student profile/roll number lookup.
- 🦙 **Vertex AI & Ollama Dual-LLM Support**: Seamlessly switch between Google Vertex AI Gemini (`gemini-4-hydrogen`) and local/cluster-hosted Ollama models (`llama3.2`, `mistral`) with autonomous tool calling.
- 🌐 **Multilingual & Hinglish AI**: Understands natural English, Romanized Hindi (Hinglish like *"meri attendance kitni hai"*, *"mere roll no kya hy"*), Romanized Telugu (Tenglish like *"Naku attendance entha undi?"*), Telugu script, and Hindi Devanagari.
- 🌍 **Google Cloud Translation Neural Integration**: Integrated with Cloud Translation v3 (`translate_text`) for instant cross-lingual translation.
- 👨‍🏫 **Faculty Portal**: Assigned subjects overview, class rosters, attendance management, and human-in-the-loop review for attendance discrepancy requests.
- 🛡️ **Administrator Portal**: System health monitoring, audit trail viewer, role-based access control, and AI telemetry.
- 🤖 **Agentic LangGraph Workflow**: Multi-step attendance correction state machine with draft preview, student confirmation, faculty routing, and automated attendance record update.
- 📚 **Academic RAG Pipeline**: PDF text extraction, chunking, Vertex AI Embeddings (`gemini-embedding-001`), prompt injection neutralization, and pgvector semantic retrieval.
- 🔌 **Model Context Protocol (MCP)**: Standalone Python MCP server exposing academic tools for LLMs.
- ☁️ **Google Cloud Deployment**: Cloud Run v2 or GKE Autopilot cluster, Cloud SQL PostgreSQL 16 + pgvector, Google Cloud Storage (GCS) encrypted storage, and Secret Manager.

---

## 🏛️ System Architecture

[![Architecture diagram of shakeer7/campusai](architecture-diagram.png)](https://gitdiagram.com/shakeer7/campusai?utm_source=readme&utm_medium=picture)

*Interactive live graph view available at [GitDiagram / shakeer7 / campusai](https://gitdiagram.com/shakeer7/campusai).*

---

## 👥 Demo Accounts (Pre-Seeded)

| Role | Email | Password | Details |
|:---|:---|:---|:---|
| **Student (Eligible)** | `student@cbit.ac.in` | `Student@123` | Rohan Reddy (Roll: `160121733001`, 78% Attendance, 8.72 CGPA) |
| **Student (Warning)** | `ananya@cbit.ac.in` | `Student@123` | Ananya Sharma (Roll: `160121733045`, 68% Attendance, Target Demo) |
| **Faculty Member** | `faculty@cbit.ac.in` | `Faculty@123` | Dr. K. Srinivas (HoD CSE, Emp: `CBIT-FAC-0104`, Approver) |
| **Administrator** | `admin@cbit.ac.in` | `Admin@123` | CBIT IT Operations (Audit Logs & System Stats) |

---

## 🛠️ Local Development & Quickstart

### Prerequisites
- Python 3.12+
- Node.js 18+
- Docker & Docker Compose (Optional for container stack)

### 1. Clone & Set Up Backend

```bash
cd campusai/backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run database seeder (initializes SQLite or PostgreSQL)
python ../database/seed/seed_data.py

# Run backend test suite
pytest tests/ -v

# Start FastAPI backend
uvicorn app.main:app --reload --port 8000
```
API Documentation will be available at `http://localhost:8000/docs`.

### 2. Set Up Frontend

```bash
cd campusai/frontend

# Install dependencies
npm install

# Start Next.js development server
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## 🐳 Docker Compose Stack

Run the entire multi-container architecture (PostgreSQL with pgvector, FastAPI, Next.js, MCP Server, Prometheus, and Grafana) with a single command:

```bash
docker-compose up -d
```

---

## 🧪 Automated Test Verification

All 32 unit, integration, and security tests can be verified with:

```bash
pytest campusai/backend/tests -v
```

Test coverage includes:
- Attendance target math (exact 75%, shortage, excess classes).
- Authentication & JWT token issuance.
- Role-Based Access Control (RBAC) and student data isolation.
- AI tool execution and session-based identity resolution.
- RAG chunking and prompt injection neutralization.
- LangGraph attendance correction state machine lifecycle.

---

## ☁️ Terraform & Google Cloud Platform (GCP) Deployment

See the comprehensive [GCP Deployment Guide](docs/deployment/gcp-deployment-guide.md) and [GitHub Actions Deployment Guide](docs/deployment/github-actions-deploy-guide.md) for step-by-step instructions on provisioning Vertex AI, Cloud SQL (pgvector), GCS, Artifact Registry, Secret Manager, and Cloud Run / GKE Autopilot.
