"""Configuration and settings management for Django Docling RAG."""

from typing import Any, Dict, Type
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


# Default configuration
DEFAULT_CONFIG: Dict[str, Any] = {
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
    # PostgresML
    "PGML_DATABASE_ALIAS": "default",
    # Async processing
    "ASYNC_PROCESSING": False,
    "ASYNC_BACKEND": None,  # e.g., 'celery' or 'rq'
}


def get_config() -> Dict[str, Any]:
    """
    Get the merged configuration from Django settings and defaults.

    Returns:
        Dict containing all configuration values.
    """
    user_config = getattr(settings, "DOCLING_RAG", {})
    config = DEFAULT_CONFIG.copy()
    config.update(user_config)
    return config


def get_setting(key: str, default: Any = None) -> Any:
    """
    Get a specific configuration value.

    Args:
        key: The configuration key to retrieve.
        default: Default value if key not found.

    Returns:
        The configuration value.
    """
    config = get_config()
    return config.get(key, default)


def validate_settings() -> None:
    """
    Validate required settings and raise ImproperlyConfigured if invalid.

    Raises:
        ImproperlyConfigured: If settings are invalid or missing.
    """
    config = get_config()

    # Validate chunk sizes
    if config["CHUNK_SIZE"] <= 0:
        raise ImproperlyConfigured("CHUNK_SIZE must be greater than 0")

    if config["CHUNK_OVERLAP"] < 0:
        raise ImproperlyConfigured("CHUNK_OVERLAP must be non-negative")

    if config["CHUNK_OVERLAP"] >= config["CHUNK_SIZE"]:
        raise ImproperlyConfigured("CHUNK_OVERLAP must be less than CHUNK_SIZE")

    # Validate top_k settings
    if config["DEFAULT_TOP_K"] <= 0:
        raise ImproperlyConfigured("DEFAULT_TOP_K must be greater than 0")

    if config["MAX_TOP_K"] < config["DEFAULT_TOP_K"]:
        raise ImproperlyConfigured("MAX_TOP_K must be >= DEFAULT_TOP_K")

    # Validate file size
    if config["MAX_FILE_SIZE_MB"] <= 0:
        raise ImproperlyConfigured("MAX_FILE_SIZE_MB must be greater than 0")

    # Validate LLM backend exists
    llm_backend = config["LLM_BACKEND"]
    if llm_backend:
        try:
            from django.utils.module_loading import import_string

            import_string(llm_backend)
        except ImportError as e:
            raise ImproperlyConfigured(
                f"Cannot import LLM_BACKEND '{llm_backend}': {e}"
            )


def get_llm_client() -> Any:
    """
    Get an instance of the configured LLM client.

    Returns:
        An instance of the LLM client class.

    Raises:
        ImproperlyConfigured: If LLM client cannot be instantiated.
    """
    from django.utils.module_loading import import_string

    config = get_config()
    llm_backend_path = config["LLM_BACKEND"]

    try:
        LLMClientClass: Type = import_string(llm_backend_path)
        return LLMClientClass(
            model_name=config["LLM_MODEL_NAME"],
            temperature=config["LLM_TEMPERATURE"],
            max_tokens=config["LLM_MAX_TOKENS"],
            timeout=config["LLM_TIMEOUT"],
        )
    except Exception as e:
        raise ImproperlyConfigured(f"Failed to instantiate LLM client: {e}")
