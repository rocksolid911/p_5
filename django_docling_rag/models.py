"""Django models for the RAG application."""

from typing import Optional
from django.db import models
from django.core.validators import FileExtensionValidator
from django.utils.translation import gettext_lazy as _
from .conf import get_setting


def get_upload_path(instance: models.Model, filename: str) -> str:
    """
    Generate upload path for documents.

    Args:
        instance: The model instance.
        filename: Original filename.

    Returns:
        Path where file should be stored.
    """
    upload_path = get_setting("DOCUMENT_UPLOAD_PATH", "rag_documents/")
    return f"{upload_path}{filename}"


class DocumentStatus(models.TextChoices):
    """Status choices for Document processing."""

    UPLOADED = "uploaded", _("Uploaded")
    PROCESSING = "processing", _("Processing")
    READY = "ready", _("Ready")
    FAILED = "failed", _("Failed")


class Document(models.Model):
    """
    Represents an uploaded document for RAG processing.

    Attributes:
        title: Document title (auto-generated from filename if not provided).
        file: The uploaded file.
        source_name: Optional source identifier.
        status: Processing status.
        num_pages: Number of pages in the document.
        doc_type: Document type (pdf, docx, etc.).
        error_message: Error details if status is FAILED.
        created_at: Timestamp of creation.
        updated_at: Timestamp of last update.
    """

    title = models.CharField(
        max_length=255,
        help_text="Document title",
    )
    file = models.FileField(
        upload_to=get_upload_path,
        validators=[
            FileExtensionValidator(
                allowed_extensions=["pdf", "doc", "docx", "txt", "md"]
            )
        ],
        help_text="Uploaded document file",
    )
    source_name = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Optional source identifier",
    )
    status = models.CharField(
        max_length=20,
        choices=DocumentStatus.choices,
        default=DocumentStatus.UPLOADED,
        db_index=True,
        help_text="Processing status",
    )
    num_pages = models.IntegerField(
        default=0,
        help_text="Number of pages in the document",
    )
    doc_type = models.CharField(
        max_length=50,
        blank=True,
        help_text="Document type (e.g., pdf, docx)",
    )
    error_message = models.TextField(
        blank=True,
        null=True,
        help_text="Error message if processing failed",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        """Meta options for Document model."""

        ordering = ["-created_at"]
        verbose_name = _("Document")
        verbose_name_plural = _("Documents")
        indexes = [
            models.Index(fields=["-created_at"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self) -> str:
        """String representation."""
        return f"{self.title} ({self.status})"

    @property
    def num_chunks(self) -> int:
        """Get the number of chunks for this document."""
        return self.chunks.count()


class DocumentChunk(models.Model):
    """
    Represents a chunk of text from a document with its embedding.

    Attributes:
        document: Reference to parent Document.
        chunk_index: Sequential index of this chunk in the document.
        text: The chunk text content.
        embedding: Vector embedding (stored as array/vector type).
        metadata: Additional metadata (page number, section, etc.).
        created_at: Timestamp of creation.
    """

    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name="chunks",
        help_text="Parent document",
    )
    chunk_index = models.IntegerField(
        help_text="Sequential index of chunk in document",
    )
    text = models.TextField(
        help_text="Chunk text content",
    )
    # Note: PostgresML vector storage - using TextField for now,
    # will be handled by PostgresML pgvector extension
    embedding = models.TextField(
        blank=True,
        null=True,
        help_text="Vector embedding (stored as PostgresML vector)",
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional metadata (page, section, etc.)",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
    )

    class Meta:
        """Meta options for DocumentChunk model."""

        ordering = ["document", "chunk_index"]
        verbose_name = _("Document Chunk")
        verbose_name_plural = _("Document Chunks")
        unique_together = [["document", "chunk_index"]]
        indexes = [
            models.Index(fields=["document", "chunk_index"]),
        ]

    def __str__(self) -> str:
        """String representation."""
        return f"Chunk {self.chunk_index} of {self.document.title}"


class QuerySession(models.Model):
    """
    Represents a RAG query session with question and answer.

    Attributes:
        question: The user's question.
        answer: The generated answer.
        llm_model_name: Name of LLM model used.
        latency_ms: Response latency in milliseconds.
        created_at: Timestamp of query.
    """

    question = models.TextField(
        help_text="User question",
    )
    answer = models.TextField(
        help_text="Generated answer",
    )
    llm_model_name = models.CharField(
        max_length=100,
        help_text="LLM model used for generation",
    )
    latency_ms = models.IntegerField(
        default=0,
        help_text="Response latency in milliseconds",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
    )

    class Meta:
        """Meta options for QuerySession model."""

        ordering = ["-created_at"]
        verbose_name = _("Query Session")
        verbose_name_plural = _("Query Sessions")
        indexes = [
            models.Index(fields=["-created_at"]),
        ]

    def __str__(self) -> str:
        """String representation."""
        question_preview = (
            self.question[:50] + "..." if len(self.question) > 50 else self.question
        )
        return f"Query: {question_preview}"

    @property
    def num_chunks_retrieved(self) -> int:
        """Get the number of chunks retrieved for this query."""
        return self.retrieved_chunks.count()


class QueryChunk(models.Model):
    """
    Represents a chunk retrieved for a specific query.

    Attributes:
        query_session: Reference to the QuerySession.
        document_chunk: Reference to the retrieved DocumentChunk.
        score: Similarity score.
    """

    query_session = models.ForeignKey(
        QuerySession,
        on_delete=models.CASCADE,
        related_name="retrieved_chunks",
        help_text="Query session",
    )
    document_chunk = models.ForeignKey(
        DocumentChunk,
        on_delete=models.CASCADE,
        related_name="query_usages",
        help_text="Retrieved chunk",
    )
    score = models.FloatField(
        help_text="Similarity score",
    )

    class Meta:
        """Meta options for QueryChunk model."""

        ordering = ["-score"]
        verbose_name = _("Query Chunk")
        verbose_name_plural = _("Query Chunks")
        indexes = [
            models.Index(fields=["query_session", "-score"]),
        ]

    def __str__(self) -> str:
        """String representation."""
        return f"Chunk for query {self.query_session.id} (score: {self.score:.2f})"
