"""Django admin configuration for RAG models."""

from django.contrib import admin
from .models import Document, DocumentChunk, QuerySession, QueryChunk


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    """Admin interface for Document model."""

    list_display = [
        "id",
        "title",
        "status",
        "doc_type",
        "num_pages",
        "num_chunks",
        "created_at",
    ]
    list_filter = ["status", "doc_type", "created_at"]
    search_fields = ["title", "source_name"]
    readonly_fields = ["created_at", "updated_at", "num_chunks"]
    fieldsets = (
        (
            "Document Information",
            {
                "fields": (
                    "title",
                    "file",
                    "source_name",
                    "doc_type",
                )
            },
        ),
        (
            "Processing Status",
            {
                "fields": (
                    "status",
                    "num_pages",
                    "error_message",
                )
            },
        ),
        (
            "Metadata",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                    "num_chunks",
                )
            },
        ),
    )


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
    """Admin interface for DocumentChunk model."""

    list_display = ["id", "document", "chunk_index", "text_preview", "created_at"]
    list_filter = ["created_at"]
    search_fields = ["text", "document__title"]
    readonly_fields = ["created_at"]
    raw_id_fields = ["document"]

    def text_preview(self, obj: DocumentChunk) -> str:
        """Return a preview of the chunk text."""
        return obj.text[:100] + "..." if len(obj.text) > 100 else obj.text

    text_preview.short_description = "Text Preview"


@admin.register(QuerySession)
class QuerySessionAdmin(admin.ModelAdmin):
    """Admin interface for QuerySession model."""

    list_display = [
        "id",
        "question_preview",
        "llm_model_name",
        "latency_ms",
        "num_chunks_retrieved",
        "created_at",
    ]
    list_filter = ["llm_model_name", "created_at"]
    search_fields = ["question", "answer"]
    readonly_fields = ["created_at", "num_chunks_retrieved"]
    fieldsets = (
        (
            "Query Information",
            {
                "fields": (
                    "question",
                    "answer",
                )
            },
        ),
        (
            "Metadata",
            {
                "fields": (
                    "llm_model_name",
                    "latency_ms",
                    "num_chunks_retrieved",
                    "created_at",
                )
            },
        ),
    )

    def question_preview(self, obj: QuerySession) -> str:
        """Return a preview of the question."""
        return obj.question[:50] + "..." if len(obj.question) > 50 else obj.question

    question_preview.short_description = "Question"


@admin.register(QueryChunk)
class QueryChunkAdmin(admin.ModelAdmin):
    """Admin interface for QueryChunk model."""

    list_display = ["id", "query_session", "document_chunk", "score"]
    list_filter = ["score"]
    raw_id_fields = ["query_session", "document_chunk"]
