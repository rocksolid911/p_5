# Contributing to Django Docling RAG

Thank you for your interest in contributing to Django Docling RAG!

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/yourusername/django-docling-rag.git`
3. Create a virtual environment: `python -m venv venv`
4. Activate it: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)
5. Install dependencies: `pip install -e ".[dev]"`

## Development Setup

### Database Setup

You'll need PostgreSQL with PostgresML extension:

```bash
# Install PostgreSQL (example for Ubuntu)
sudo apt-get install postgresql postgresql-contrib

# Install PostgresML
# Follow instructions at: https://postgresml.org/docs/guides/setup/quick_start_with_docker
```

### Running Tests

```bash
pytest
```

### Code Style

We use:
- **black** for code formatting: `black django_docling_rag/`
- **flake8** for linting: `flake8 django_docling_rag/`
- **mypy** for type checking: `mypy django_docling_rag/`

Please ensure all checks pass before submitting a PR.

## Pull Request Process

1. Create a feature branch: `git checkout -b feature/your-feature-name`
2. Make your changes
3. Add tests for new functionality
4. Ensure all tests pass
5. Update documentation as needed
6. Commit with clear messages
7. Push to your fork
8. Open a Pull Request

## Code Guidelines

- Follow PEP 8 style guide
- Use type hints for all function signatures
- Write docstrings for all public functions and classes
- Keep functions focused and modular
- Add unit tests for new features

## Reporting Issues

Please use the GitHub issue tracker and include:
- Description of the issue
- Steps to reproduce
- Expected vs actual behavior
- Environment details (Python version, Django version, etc.)

## Questions?

Feel free to open an issue for questions or discussions.

Thank you for contributing!
