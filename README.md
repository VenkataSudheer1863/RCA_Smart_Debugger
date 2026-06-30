# AI-Powered GitHub Codebase Context Builder & RCA Issue Analysis Platform

A fully functional local web application that allows users to create projects connected to GitHub repositories via webhooks, automatically ingest codebase and documents, build vectorized contextual knowledge bases, and enable Root Cause Analysis (RCA) on GitHub issues using LLM assistance.

## 🎯 Features

### Core Functionality
- **Project Management**: Create and manage multiple isolated projects
- **GitHub Webhook Integration**: Automatic repository sync on push events
- **GitHub Issues Sync**: Automatic issue ingestion and tracking
- **Multi-Language Parsing**: Support for Python, JavaScript, TypeScript, Java, Go, Rust, C/C++, C#, PHP, Ruby, Swift, Kotlin, and more
- **Business Document Processing**: Extract rules from PDF, DOCX, TXT, MD files
- **Vector Embeddings**: Fast BAAI/bge-small-en-v1.5 model for semantic search
- **FAISS Vector Store**: Efficient similarity search per project
- **AI-Powered RCA**: Azure OpenAI GPT-4 for root cause analysis
- **Issue Cards UI**: Visual display of GitHub issues with filtering
- **Detailed RCA Reports**: Comprehensive analysis with code snippets and recommendations

### Architecture Highlights
- **Project Isolation**: Each project has its own database, vector store, and context
- **Webhook-Driven Updates**: Automatic context refresh on repository changes
- **AST-Based Parsing**: Intelligent code chunking using tree-sitter
- **Contextual Embeddings**: 800-token chunks with 150-token overlap
- **Top-K Retrieval**: Semantic search for relevant code and documentation

## 📋 Requirements

- Python 3.9+
- Node.js 18+ (for React frontend)
- Azure OpenAI API access
- Git

## 🚀 Installation

### 1. Clone Repository

```bash
git clone <repository-url>
cd smart-debugger
```

### 2. Backend Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
```

Edit `.env` with your Azure OpenAI credentials:

```env
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key
AZURE_OPENAI_DEPLOYMENT=gpt-4
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

### 3. Frontend Setup

```bash
cd frontend_react
npm install
```

## 🏃 Running the Application

### Start Backend (Terminal 1)

```bash
# Windows
python -m uvicorn app.main:app --reload --port 8001

# Linux/Mac
uvicorn app.main:app --reload --port 8001
```

### Start Frontend (Terminal 2)

```bash
cd frontend_react
npm run dev
```

Access the application at `http://localhost:3000`

## 📖 Usage Workflow

### 1. Create Project

1. Open the dashboard at `http://localhost:3000`
2. Click "Create New Project"
3. Enter project name and optional GitHub repository URL
4. Copy the webhook URL provided

### 2. Setup GitHub Webhook

1. Go to your GitHub repository
2. Navigate to **Settings → Webhooks → Add webhook**
3. Paste the webhook URL: `http://your-server-url/webhooks/github`
4. Select events:
   - ✅ push
   - ✅ issues
   - ✅ issue_comment
   - ✅ pull_request
   - ✅ release
5. Click "Add webhook"

### 3. Ingest Repository

The repository will be automatically ingested when:
- You create a project with a GitHub URL
- A push event is received via webhook

Manual ingestion via API:
```bash
POST /api/projects/{project_name}/ingest/github
{
  "repo_url_or_path": "https://github.com/user/repo"
}
```

### 4. Upload Business Documents (Optional)

Upload PDF, DOCX, TXT, or MD files containing business requirements:

```bash
POST /api/projects/{project_name}/ingest/business-docs
```

### 5. Build Context

Generate embeddings and build unified context:

```bash
POST /api/projects/{project_name}/context/build
```

### 6. View GitHub Issues

Issues are automatically synced via webhook. View them as cards on the project page with:
- Issue ID and title
- Priority and state badges
- Description preview
- Labels and metadata
- Quick analyze button

### 7. Run RCA Analysis

Click "Run RCA Analysis" to analyze all issues or click "Analyze" on individual issue cards.

The AI will provide:
- Root cause type
- Impacted file and method
- Current vs expected logic
- Resolution recommendations
- Suggested code snippets
- Confidence score

## 🔧 API Endpoints

### Projects
- `POST /api/projects/create` - Create new project
- `GET /api/projects/list` - List all projects
- `GET /api/projects/{name}` - Get project details
- `DELETE /api/projects/{name}` - Delete project

### Repository
- `POST /api/projects/{name}/ingest/github` - Ingest repository
- `POST /api/projects/{name}/ingest/business-docs` - Upload documents
- `POST /api/projects/{name}/context/build` - Build context

### Issues
- `GET /api/projects/{name}/tickets/list` - List issues (with state filter)
- `GET /api/projects/{name}/tickets/{ticket_id}` - Get issue details
- `POST /api/projects/{name}/jira/process` - Process tickets manually

### RCA
- `POST /api/projects/{name}/rca/analyze` - Run RCA analysis
- `GET /api/projects/{name}/rca/{ticket_id}` - Get RCA result

### Webhooks
- `POST /webhooks/github` - GitHub webhook endpoint

## 🗂️ Project Structure

```
.
├── app/
│   ├── api/
│   │   ├── projects.py          # Project management endpoints
│   │   └── webhooks.py          # GitHub webhook handler
│   ├── database/
│   │   ├── models.py            # SQLAlchemy models
│   │   └── project_db.py        # Project-specific DB management
│   ├── parsers/
│   │   ├── orchestrator.py      # Multi-language parser orchestrator
│   │   ├── python_parser.py     # Python AST parser
│   │   ├── js_parser.py         # JavaScript/TypeScript parser
│   │   └── universal_parser.py  # Universal tree-sitter parser
│   ├── embeddings/
│   │   └── generator.py         # Embedding generation
│   ├── vector_store/
│   │   └── project_faiss.py     # FAISS vector store per project
│   ├── context_engine/
│   │   └── project_builder.py   # Context building
│   ├── rca_engine/
│   │   └── analyzer.py          # RCA analysis engine
│   ├── github/
│   │   └── clone.py             # Repository cloning
│   ├── config.py                # Configuration
│   ├── main.py                  # FastAPI application
│   └── project_manager.py       # Project management
├── frontend_react/
│   ├── src/
│   │   ├── components/          # React components
│   │   ├── pages/               # Page components
│   │   ├── services/            # API services
│   │   └── App.jsx              # Main app
│   ├── package.json
│   └── vite.config.js
├── projects/                    # Project data (auto-created)
│   └── {project_name}/
│       ├── database/
│       ├── faiss_index/
│       ├── cloned_repos/
│       └── uploaded_docs/
├── requirements.txt
├── .env.example
└── README.md
```

## 🔐 Security

### Webhook Signature Verification

To enable webhook signature verification, set the `GITHUB_WEBHOOK_SECRET` environment variable:

```env
GITHUB_WEBHOOK_SECRET=your-webhook-secret
```

Uncomment the verification code in `app/api/webhooks.py`.

## 🎨 Frontend Features

### Dashboard
- Project cards with statistics
- Create new project modal
- Webhook setup instructions

### Project Page
- Issue cards with visual badges
- Filter by state (open/closed)
- Bulk RCA analysis
- Individual issue analysis

### Issue Details
- Full issue description
- Labels and metadata
- RCA analysis panel with:
  - Impacted location
  - Root cause analysis
  - Current vs expected logic
  - Resolution recommendations
  - Code snippets

## 🧪 Testing Webhook Locally

Use ngrok to expose your local server:

```bash
ngrok http 8001
```

Use the ngrok URL for the GitHub webhook:
```
https://your-ngrok-url.ngrok.io/webhooks/github
```

## 📊 Database Schema

### Projects Table
- Project metadata and statistics

### Tickets Table
- `ticket_id`: Unique identifier (e.g., GH-123)
- `summary`: Issue title
- `description`: Issue body
- `state`: open/closed/in_progress
- `priority`: High/Medium/Low
- `labels`: JSON array
- `github_issue_number`: GitHub issue number

### RCA Results Table
- Root cause analysis results
- Impacted files and methods
- Resolution logic
- Suggested code snippets
- Confidence scores

### Code Metadata Table
- Parsed code blocks
- AST information
- Dependencies

### Business Rules Table
- Extracted business rules
- Source documents
- Categories

## 🔄 Webhook Event Handling

### Push Event
1. Receive push notification
2. Clear old code context
3. Pull latest repository
4. Re-parse all files
5. Rebuild embeddings
6. Update vector store

### Issues Event
1. Receive issue notification
2. Extract issue data
3. Generate embedding
4. Store in database
5. Display in UI

### Issue Comment Event
1. Receive comment notification
2. Append to issue description
3. Update database

## 🚀 Performance

- **Embedding Model**: BAAI/bge-small-en-v1.5 (384D, CPU-friendly)
- **Chunking**: 800 tokens with 150 overlap
- **Batch Processing**: 32 items per batch
- **Top-K Retrieval**: 10 most relevant chunks
- **Parallel Parsing**: 8 workers

## 📝 Environment Variables

```env
# Azure OpenAI (Required)
AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_DEPLOYMENT=gpt-4
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Embedding Model
EMBEDDING_MODEL=BAAI/bge-small-en-v1.5

# Database
DATABASE_URL=sqlite:///./debugger.db

# Paths
CLONE_DIR=./cloned_repos
DOCS_DIR=./uploaded_docs
FAISS_INDEX_DIR=./faiss_index

# Processing
MAX_FILE_SIZE_MB=50
BATCH_SIZE=32
TOP_K_RETRIEVAL=10
MAX_WORKERS=8

# GitHub Webhook (Optional)
GITHUB_WEBHOOK_SECRET=
```

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

MIT License

## 🙏 Acknowledgments

- Azure OpenAI for LLM capabilities
- BAAI for the BGE embedding model
- FAISS for vector similarity search
- Tree-sitter for AST parsing
- React and Vite for the frontend
