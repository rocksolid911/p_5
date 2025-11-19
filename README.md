# Django Docling RAG

A production-ready, reusable Python package that implements a complete RAG (Retrieval-Augmented Generation) application using IBM's Docling for document parsing, Django REST Framework for the backend API, PostgreSQL as the main database, and PostgresML for vector search and ML inference.

## Features

- 📄 **Document Processing**: Parse PDF, DOC, DOCX, TXT, and MD files using IBM Docling
- 🔍 **Vector Search**: PostgresML-powered semantic search with cosine similarity
- 🤖 **RAG Pipeline**: Complete retrieval-augmented generation with configurable LLM backends
- 🔌 **Pluggable Design**: Easy integration into any Django project
- 🎯 **REST API**: Full-featured DRF API with document upload, querying, and history
- ⚡ **Production-Ready**: Type hints, error handling, logging, and comprehensive configuration
- 🧪 **Tested**: Unit tests for core services
- 📊 **Admin Interface**: Django admin integration for managing documents and queries

## Tech Stack

- **Backend**: Django 4.0+ with Django REST Framework
- **Database**: PostgreSQL with PostgresML extension
- **Document Parsing**: IBM Docling (with fallbacks to PyPDF2 and python-docx)
- **Vector Operations**: PostgresML for embeddings and similarity search
- **LLM**: Configurable (default: OpenAI API, extensible to other providers)
- **Python**: 3.9+

## Installation

### 1. Install the Package

```bash
pip install django-docling-rag
```

Or install from source:

```bash
git clone https://github.com/yourusername/django-docling-rag.git
cd django-docling-rag
pip install -e .
```

### 2. PostgreSQL and PostgresML Setup

You need PostgreSQL with the PostgresML extension installed.

#### Option A: Using Docker (Recommended for Development)

```bash
docker run -d \
  -e POSTGRES_PASSWORD=password \
  -p 5432:5432 \
  -v pgml_data:/var/lib/postgresql \
  ghcr.io/postgresml/postgresml:2.7.9
```

#### Option B: Manual Installation

Follow the [PostgresML installation guide](https://postgresml.org/docs/guides/setup).

### 3. Django Project Configuration

Add to your `settings.py`:

```python
INSTALLED_APPS = [
    # ... your other apps
    'rest_framework',
    'django_docling_rag',
]

# Database configuration with PostgresML
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'your_database',
        'USER': 'your_user',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

# Django Docling RAG Configuration
DOCLING_RAG = {
    # Embedding configuration
    "EMBEDDING_MODEL": "text-embedding-3-small",
    "EMBEDDING_DIMENSION": 1536,

    # Chunking configuration
    "CHUNK_SIZE": 512,
    "CHUNK_OVERLAP": 50,
    "MAX_CHUNK_SIZE": 2000,

    # RAG configuration
    "DEFAULT_TOP_K": 5,
    "MAX_TOP_K": 20,
    "SIMILARITY_THRESHOLD": 0.7,

    # LLM configuration
    "LLM_BACKEND": "django_docling_rag.llm.openai_client.OpenAIClient",
    "LLM_MODEL_NAME": "gpt-4o-mini",
    "LLM_TEMPERATURE": 0.7,
    "LLM_MAX_TOKENS": 1000,
    "LLM_TIMEOUT": 30,

    # Document processing
    "ALLOWED_EXTENSIONS": [".pdf", ".doc", ".docx", ".txt", ".md"],
    "MAX_FILE_SIZE_MB": 50,
    "DOCUMENT_UPLOAD_PATH": "rag_documents/",
}

# OpenAI API Key (or use .env file)
OPENAI_API_KEY = "your-openai-api-key"

# Media files configuration
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
```

### 4. URL Configuration

Add to your `urls.py`:

```python
from django.urls import path, include

urlpatterns = [
    # ... your other URLs
    path('api/rag/', include('django_docling_rag.urls')),
]
```

### 5. Run Migrations

```bash
python manage.py migrate
```

### 6. Enable PostgresML Extension

```sql
-- Connect to your database and run:
CREATE EXTENSION IF NOT EXISTS pgml;
CREATE EXTENSION IF NOT EXISTS vector;
```

## Usage

### API Endpoints

#### 1. Upload a Document

```bash
curl -X POST http://localhost:8000/api/rag/documents/ \
  -F "file=@/path/to/document.pdf" \
  -F "title=My Research Paper" \
  -F "source_name=arxiv"
```

**Response:**
```json
{
  "id": 1,
  "title": "My Research Paper",
  "file": "/media/rag_documents/document.pdf",
  "source_name": "arxiv",
  "status": "ready",
  "doc_type": "pdf",
  "num_pages": 10,
  "num_chunks": 25,
  "error_message": null,
  "created_at": "2025-01-15T10:30:00Z",
  "updated_at": "2025-01-15T10:30:15Z"
}
```

#### 2. List Documents

```bash
curl http://localhost:8000/api/rag/documents/
```

**Response:**
```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "title": "My Research Paper",
      "status": "ready",
      "doc_type": "pdf",
      "num_pages": 10,
      "num_chunks": 25,
      "created_at": "2025-01-15T10:30:00Z",
      "updated_at": "2025-01-15T10:30:15Z"
    }
  ]
}
```

#### 3. Query Documents (RAG)

```bash
curl -X POST http://localhost:8000/api/rag/query/ \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the main findings of the research?",
    "document_ids": [1],
    "top_k": 5
  }'
```

**Response:**
```json
{
  "query_id": 42,
  "answer": "Based on the provided context, the main findings of the research are...",
  "question": "What are the main findings of the research?",
  "chunks": [
    {
      "chunk_id": 15,
      "document_id": 1,
      "document_title": "My Research Paper",
      "score": 0.92,
      "text_preview": "The primary findings indicate that..."
    }
  ],
  "model": "gpt-4o-mini",
  "latency_ms": 1250,
  "tokens_used": 450
}
```

#### 4. Get Query History

```bash
curl http://localhost:8000/api/rag/queries/
```

#### 5. Get Query Details

```bash
curl http://localhost:8000/api/rag/queries/42/
```

**Response includes full chunk texts and metadata.**

#### 6. Get Document Chunks

```bash
curl http://localhost:8000/api/rag/documents/1/chunks/
```

#### 7. Delete Document

```bash
curl -X DELETE http://localhost:8000/api/rag/documents/1/
```

### Python API Usage

You can also use the services directly in your Django code:

```python
from django_docling_rag.services import DocumentProcessor, RAGPipeline
from django_docling_rag.models import Document

# Process a document
document = Document.objects.get(id=1)
processor = DocumentProcessor()
processor.process_document(document)

# Execute a RAG query
pipeline = RAGPipeline()
result = pipeline.query(
    question="What is the capital of France?",
    top_k=5,
    document_ids=[1, 2, 3]
)

print(result['answer'])
```

## Configuration Options

| Setting | Default | Description |
|---------|---------|-------------|
| `EMBEDDING_MODEL` | `"text-embedding-3-small"` | Embedding model name |
| `EMBEDDING_DIMENSION` | `1536` | Embedding vector dimension |
| `CHUNK_SIZE` | `512` | Maximum chunk size in characters |
| `CHUNK_OVERLAP` | `50` | Overlap between chunks |
| `DEFAULT_TOP_K` | `5` | Default number of chunks to retrieve |
| `MAX_TOP_K` | `20` | Maximum allowed top_k value |
| `SIMILARITY_THRESHOLD` | `0.7` | Minimum similarity score (0-1) |
| `LLM_BACKEND` | `"django_docling_rag.llm.openai_client.OpenAIClient"` | LLM client class path |
| `LLM_MODEL_NAME` | `"gpt-4o-mini"` | LLM model name |
| `LLM_TEMPERATURE` | `0.7` | LLM temperature (0-1) |
| `LLM_MAX_TOKENS` | `1000` | Maximum tokens to generate |
| `ALLOWED_EXTENSIONS` | `[".pdf", ".doc", ".docx", ".txt", ".md"]` | Allowed file types |
| `MAX_FILE_SIZE_MB` | `50` | Maximum file size |

## Custom LLM Backend

You can create custom LLM backends by extending `BaseLLMClient`:

```python
from django_docling_rag.llm.base import BaseLLMClient, LLMResponse

class MyCustomLLMClient(BaseLLMClient):
    def generate(self, prompt, system_prompt=None, **kwargs):
        # Your implementation here
        return LLMResponse(
            content="Generated response",
            model=self.model_name,
            tokens_used=100,
            latency_ms=500
        )

    def generate_with_context(self, question, context, system_prompt=None, **kwargs):
        # Your RAG implementation
        rag_prompt = self._build_rag_prompt(question, context)
        return self.generate(rag_prompt, system_prompt, **kwargs)
```

Then configure it in settings:

```python
DOCLING_RAG = {
    "LLM_BACKEND": "myapp.llm.MyCustomLLMClient",
}
```

## Development

### Setup Development Environment

```bash
# Clone repository
git clone https://github.com/yourusername/django-docling-rag.git
cd django-docling-rag

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Code formatting
black django_docling_rag/

# Linting
flake8 django_docling_rag/

# Type checking
mypy django_docling_rag/
```

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Client Application                    │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│                  Django REST Framework                   │
│  ┌────────────┐  ┌────────────┐  ┌────────────────┐    │
│  │ Documents  │  │ RAG Query  │  │ Query History  │    │
│  │  ViewSet   │  │  ViewSet   │  │    ViewSet     │    │
│  └────────────┘  └────────────┘  └────────────────┘    │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│                   Service Layer                          │
│  ┌──────────────────┐  ┌──────────────────────────┐    │
│  │ DocumentProcessor│  │     RAGPipeline          │    │
│  │  - Parse         │  │  - Query Embedding       │    │
│  │  - Chunk         │  │  - Vector Search         │    │
│  │  - Embed         │  │  - LLM Generation        │    │
│  └──────────────────┘  └──────────────────────────┘    │
└───────────────────────┬─────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
        ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│   Docling    │ │  PostgresML  │ │  LLM Client  │
│   Parser     │ │  Embeddings  │ │   (OpenAI)   │
└──────────────┘ └──────────────┘ └──────────────┘
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Credits

- **IBM Docling**: Document parsing and extraction
- **PostgresML**: Vector embeddings and similarity search
- **Django REST Framework**: API framework
- **OpenAI**: LLM provider (default)

## Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/django-docling-rag/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/django-docling-rag/discussions)
- **Documentation**: [Full Documentation](https://github.com/yourusername/django-docling-rag#readme)

## Roadmap

- [ ] Async document processing with Celery/RQ
- [ ] Streaming responses for RAG queries
- [ ] Multi-modal document support (images, tables)
- [ ] Advanced chunking strategies (semantic, hierarchical)
- [ ] Query caching and optimization
- [ ] GraphQL API support
- [ ] Admin dashboard for analytics

---

**Made with ❤️ for the Django community**
