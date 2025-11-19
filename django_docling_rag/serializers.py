"""DRF serializers for RAG API."""

from typing import Dict, Any
from rest_framework import serializers
from .models import Document, DocumentChunk, QuerySession, QueryChunk
from .conf import get_setting


class DocumentChunkSerializer(serializers.ModelSerializer):
    """Serializer for DocumentChunk model."""

    text_preview = serializers.SerializerMethodField()

    class Meta:
        model = DocumentChunk
        fields = [
            "id",
            "chunk_index",
            "text",
            "text_preview",
            "metadata",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_text_preview(self, obj: DocumentChunk) -> str:
        """Return a preview of the chunk text."""
        max_length = 200
        if len(obj.text) > max_length:
            return obj.text[:max_length] + "..."
        return obj.text


class DocumentListSerializer(serializers.ModelSerializer):
    """Serializer for Document list view."""

    num_chunks = serializers.IntegerField(read_only=True)

    class Meta:
        model = Document
        fields = [
            "id",
            "title",
            "status",
            "doc_type",
            "num_pages",
            "num_chunks",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "doc_type",
            "num_pages",
            "num_chunks",
            "created_at",
            "updated_at",
        ]


class DocumentDetailSerializer(serializers.ModelSerializer):
    """Serializer for Document detail view."""

    num_chunks = serializers.IntegerField(read_only=True)

    class Meta:
        model = Document
        fields = [
            "id",
            "title",
            "file",
            "source_name",
            "status",
            "doc_type",
            "num_pages",
            "num_chunks",
            "error_message",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "doc_type",
            "num_pages",
            "num_chunks",
            "error_message",
            "created_at",
            "updated_at",
        ]


class DocumentUploadSerializer(serializers.ModelSerializer):
    """Serializer for document upload."""

    class Meta:
        model = Document
        fields = ["id", "title", "file", "source_name"]
        read_only_fields = ["id"]

    def validate_file(self, value: Any) -> Any:
        """Validate uploaded file."""
        # Check file extension
        allowed_extensions = get_setting(
            "ALLOWED_EXTENSIONS", [".pdf", ".doc", ".docx", ".txt", ".md"]
        )

        file_extension = "." + value.name.split(".")[-1].lower()
        if file_extension not in allowed_extensions:
            raise serializers.ValidationError(
                f"File type not supported. Allowed types: {', '.join(allowed_extensions)}"
            )

        # Check file size
        max_size_mb = get_setting("MAX_FILE_SIZE_MB", 50)
        max_size_bytes = max_size_mb * 1024 * 1024

        if value.size > max_size_bytes:
            raise serializers.ValidationError(
                f"File size exceeds maximum allowed size of {max_size_mb}MB"
            )

        return value

    def create(self, validated_data: Dict[str, Any]) -> Document:
        """Create document and set default title if not provided."""
        if not validated_data.get("title"):
            # Use filename as title
            file = validated_data.get("file")
            if file:
                validated_data["title"] = file.name

        return super().create(validated_data)


class RAGQuerySerializer(serializers.Serializer):
    """Serializer for RAG query request."""

    question = serializers.CharField(
        required=True,
        allow_blank=False,
        help_text="The question to ask",
    )
    document_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        allow_empty=True,
        help_text="Optional list of document IDs to search within",
    )
    top_k = serializers.IntegerField(
        required=False,
        min_value=1,
        help_text="Number of chunks to retrieve (default from settings)",
    )
    similarity_threshold = serializers.FloatField(
        required=False,
        min_value=0.0,
        max_value=1.0,
        help_text="Minimum similarity score threshold",
    )

    def validate_top_k(self, value: int) -> int:
        """Validate top_k doesn't exceed maximum."""
        max_top_k = get_setting("MAX_TOP_K", 20)
        if value > max_top_k:
            raise serializers.ValidationError(f"top_k cannot exceed {max_top_k}")
        return value


class RetrievedChunkSerializer(serializers.Serializer):
    """Serializer for retrieved chunks in query response."""

    chunk_id = serializers.IntegerField()
    document_id = serializers.IntegerField()
    document_title = serializers.CharField()
    score = serializers.FloatField()
    text_preview = serializers.CharField()


class RAGQueryResponseSerializer(serializers.Serializer):
    """Serializer for RAG query response."""

    query_id = serializers.IntegerField()
    answer = serializers.CharField()
    question = serializers.CharField()
    chunks = RetrievedChunkSerializer(many=True)
    model = serializers.CharField()
    latency_ms = serializers.IntegerField()
    tokens_used = serializers.IntegerField(required=False)


class QueryChunkDetailSerializer(serializers.ModelSerializer):
    """Serializer for QueryChunk in detail view."""

    chunk_id = serializers.IntegerField(source="document_chunk.id")
    document_id = serializers.IntegerField(source="document_chunk.document.id")
    document_title = serializers.CharField(source="document_chunk.document.title")
    text = serializers.CharField(source="document_chunk.text")
    metadata = serializers.JSONField(source="document_chunk.metadata")

    class Meta:
        model = QueryChunk
        fields = [
            "chunk_id",
            "document_id",
            "document_title",
            "score",
            "text",
            "metadata",
        ]


class QuerySessionListSerializer(serializers.ModelSerializer):
    """Serializer for QuerySession list view."""

    num_chunks_retrieved = serializers.IntegerField(read_only=True)

    class Meta:
        model = QuerySession
        fields = [
            "id",
            "question",
            "answer",
            "llm_model_name",
            "latency_ms",
            "num_chunks_retrieved",
            "created_at",
        ]
        read_only_fields = fields


class QuerySessionDetailSerializer(serializers.ModelSerializer):
    """Serializer for QuerySession detail view."""

    chunks = QueryChunkDetailSerializer(source="retrieved_chunks", many=True)
    num_chunks_retrieved = serializers.IntegerField(read_only=True)

    class Meta:
        model = QuerySession
        fields = [
            "id",
            "question",
            "answer",
            "llm_model_name",
            "latency_ms",
            "num_chunks_retrieved",
            "chunks",
            "created_at",
        ]
        read_only_fields = fields
