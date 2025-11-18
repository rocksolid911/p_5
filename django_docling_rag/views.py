"""DRF views and viewsets for RAG API."""

import logging
from typing import Any
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404

from .models import Document, DocumentChunk, QuerySession
from .serializers import (
    DocumentListSerializer,
    DocumentDetailSerializer,
    DocumentUploadSerializer,
    DocumentChunkSerializer,
    RAGQuerySerializer,
    RAGQueryResponseSerializer,
    QuerySessionListSerializer,
    QuerySessionDetailSerializer,
)
from .services.rag_pipeline import DocumentProcessor, RAGPipeline

logger = logging.getLogger(__name__)


class DocumentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Document operations.

    Provides:
    - List documents (GET /api/rag/documents/)
    - Create/upload document (POST /api/rag/documents/)
    - Retrieve document details (GET /api/rag/documents/{id}/)
    - Delete document (DELETE /api/rag/documents/{id}/)
    - Process document (POST /api/rag/documents/{id}/process/)
    """

    queryset = Document.objects.all().order_by("-created_at")
    parser_classes = [MultiPartParser, FormParser]

    def get_serializer_class(self) -> type:
        """Return appropriate serializer based on action."""
        if self.action == "create":
            return DocumentUploadSerializer
        elif self.action == "list":
            return DocumentListSerializer
        else:
            return DocumentDetailSerializer

    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """
        Upload and process a new document.

        Accepts multipart/form-data with:
        - file: The document file
        - title: Optional title (uses filename if not provided)
        - source_name: Optional source identifier
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = serializer.save()

        # Process document asynchronously or synchronously based on settings
        try:
            processor = DocumentProcessor()
            processor.process_document(document)
        except Exception as e:
            logger.error(f"Document processing failed: {e}")
            # Document status will be set to FAILED by processor

        # Return document details
        detail_serializer = DocumentDetailSerializer(document)
        return Response(detail_serializer.data, status=status.HTTP_201_CREATED)

    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Delete a document and its associated chunks."""
        instance = self.get_object()
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"])
    def process(self, request: Request, pk: int = None) -> Response:
        """
        Manually trigger document processing.

        Useful for reprocessing failed documents.
        """
        document = self.get_object()

        try:
            processor = DocumentProcessor()
            processor.process_document(document)

            serializer = DocumentDetailSerializer(document)
            return Response(serializer.data)

        except Exception as e:
            logger.error(f"Document processing failed: {e}")
            return Response(
                {"error": f"Processing failed: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=True, methods=["get"])
    def chunks(self, request: Request, pk: int = None) -> Response:
        """
        Get all chunks for a document.

        Returns paginated list of document chunks.
        """
        document = self.get_object()
        chunks = DocumentChunk.objects.filter(document=document).order_by(
            "chunk_index"
        )

        # Simple pagination
        page_size = 20
        page = int(request.query_params.get("page", 1))
        offset = (page - 1) * page_size
        paginated_chunks = chunks[offset : offset + page_size]

        serializer = DocumentChunkSerializer(paginated_chunks, many=True)

        return Response(
            {
                "count": chunks.count(),
                "page": page,
                "page_size": page_size,
                "results": serializer.data,
            }
        )


class RAGQueryViewSet(viewsets.ViewSet):
    """
    ViewSet for RAG query operations.

    Provides:
    - Execute RAG query (POST /api/rag/query/)
    """

    def create(self, request: Request) -> Response:
        """
        Execute a RAG query.

        Request body:
        {
            "question": "Your question here",
            "document_ids": [1, 2, 3],  // optional
            "top_k": 5,  // optional
            "similarity_threshold": 0.7  // optional
        }

        Response:
        {
            "query_id": 123,
            "answer": "Generated answer...",
            "question": "Your question",
            "chunks": [...],
            "model": "gpt-4",
            "latency_ms": 1500,
            "tokens_used": 450
        }
        """
        serializer = RAGQuerySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            pipeline = RAGPipeline()
            result = pipeline.query(
                question=serializer.validated_data["question"],
                top_k=serializer.validated_data.get("top_k"),
                document_ids=serializer.validated_data.get("document_ids"),
                similarity_threshold=serializer.validated_data.get(
                    "similarity_threshold"
                ),
            )

            response_serializer = RAGQueryResponseSerializer(data=result)
            response_serializer.is_valid(raise_exception=True)

            return Response(response_serializer.data)

        except Exception as e:
            logger.error(f"RAG query failed: {e}")
            return Response(
                {"error": f"Query failed: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class QuerySessionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for QuerySession operations (read-only).

    Provides:
    - List query history (GET /api/rag/queries/)
    - Retrieve query details (GET /api/rag/queries/{id}/)
    """

    queryset = QuerySession.objects.all().order_by("-created_at")

    def get_serializer_class(self) -> type:
        """Return appropriate serializer based on action."""
        if self.action == "list":
            return QuerySessionListSerializer
        else:
            return QuerySessionDetailSerializer

    def retrieve(self, request: Request, pk: int = None) -> Response:
        """
        Get detailed information about a query session.

        Includes all retrieved chunks with full text.
        """
        queryset = QuerySession.objects.prefetch_related(
            "retrieved_chunks__document_chunk__document"
        )
        query_session = get_object_or_404(queryset, pk=pk)

        serializer = self.get_serializer(query_session)
        return Response(serializer.data)
