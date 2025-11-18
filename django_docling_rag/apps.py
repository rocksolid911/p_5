"""Django app configuration for django_docling_rag."""

from django.apps import AppConfig


class DjangoDoclingRagConfig(AppConfig):
    """Configuration for the Django Docling RAG application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "django_docling_rag"
    verbose_name = "Django Docling RAG"

    def ready(self) -> None:
        """
        Import and validate settings when Django starts.
        """
        from .conf import validate_settings

        validate_settings()
