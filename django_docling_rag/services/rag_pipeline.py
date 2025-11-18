"""RAG pipeline orchestration service."""

from typing import List, Optional, Dict, Any, Tuple
import time
import logging
from django.db import transaction

from ..models import Document, DocumentChunk, QuerySession, QueryChunk, DocumentStatus
from .embeddings import EmbeddingService
from .docling_parser import DoclingParser
from .chunking import ChunkingService
from ..conf import get_setting, get_llm_client
from ..llm.base import LLMResponse

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """
    Handles document processing pipeline: parse -> chunk -> embed.
    """

    def __init__(self) -> None:
        """Initialize document processor."""
        self.parser = DoclingParser()
        self.chunking_service = ChunkingService()
        self.embedding_service = EmbeddingService()

    def process_document(self, document: Document) -> None:
        """
        Process a document through the full pipeline.

        Args:
            document: Document instance to process.

        Updates document status and creates chunks with embeddings.
        """
        try:
            # Update status
            document.status = DocumentStatus.PROCESSING
            document.save(update_fields=["status", "updated_at"])

            # Parse document
            logger.info(f"Parsing document {document.id}: {document.title}")
            parsed = self.parser.parse_document(document.file.path)

            # Update document metadata
            document.num_pages = parsed.num_pages
            document.doc_type = parsed.doc_type
            document.save(update_fields=["num_pages", "doc_type", "updated_at"])

            # Chunk the document
            logger.info(f"Chunking document {document.id}")
            chunks = self.chunking_service.chunk_pages(parsed.pages)

            # Create chunks and generate embeddings
            logger.info(
                f"Creating {len(chunks)} chunks with embeddings for document {document.id}"
            )

            with transaction.atomic():
                for chunk in chunks:
                    # Generate embedding
                    embedding = self.embedding_service.generate_embedding(chunk.text)

                    # Create DocumentChunk
                    doc_chunk = DocumentChunk.objects.create(
                        document=document,
                        chunk_index=chunk.index,
                        text=chunk.text,
                        metadata=chunk.metadata,
                    )

                    # Store embedding
                    self.embedding_service.store_embedding(doc_chunk.id, embedding)

            # Update status to ready
            document.status = DocumentStatus.READY
            document.save(update_fields=["status", "updated_at"])

            logger.info(f"Successfully processed document {document.id}")

        except Exception as e:
            logger.error(f"Failed to process document {document.id}: {e}")
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            document.save(update_fields=["status", "error_message", "updated_at"])
            raise


class RAGPipeline:
    """
    Main RAG pipeline for question answering.

    Handles: query -> embed -> search -> retrieve -> generate.
    """

    def __init__(self) -> None:
        """Initialize RAG pipeline."""
        self.embedding_service = EmbeddingService()
        self.llm_client = get_llm_client()

    def query(
        self,
        question: str,
        top_k: Optional[int] = None,
        document_ids: Optional[List[int]] = None,
        similarity_threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Execute RAG query pipeline.

        Args:
            question: User's question.
            top_k: Number of chunks to retrieve.
            document_ids: Optional filter by document IDs.
            similarity_threshold: Minimum similarity score.

        Returns:
            Dictionary with answer, chunks, and metadata.
        """
        start_time = time.time()

        # Validate and set defaults
        if not question or not question.strip():
            raise ValueError("Question cannot be empty")

        if top_k is None:
            top_k = get_setting("DEFAULT_TOP_K", 5)

        max_top_k = get_setting("MAX_TOP_K", 20)
        if top_k > max_top_k:
            top_k = max_top_k

        # Step 1: Generate query embedding
        logger.info(f"Generating embedding for query: {question[:100]}...")
        query_embedding = self.embedding_service.generate_embedding(question)

        # Step 2: Retrieve relevant chunks
        logger.info(f"Searching for top {top_k} similar chunks")
        chunk_results = self.embedding_service.similarity_search(
            query_embedding=query_embedding,
            top_k=top_k,
            document_ids=document_ids,
            threshold=similarity_threshold,
        )

        if not chunk_results:
            return {
                "answer": "I couldn't find any relevant information to answer your question.",
                "question": question,
                "chunks": [],
                "model": self.llm_client.model_name,
                "latency_ms": int((time.time() - start_time) * 1000),
            }

        # Step 3: Retrieve chunk objects
        chunk_ids = [chunk_id for chunk_id, _ in chunk_results]
        chunks = DocumentChunk.objects.filter(id__in=chunk_ids).select_related(
            "document"
        )

        # Create chunk lookup
        chunk_lookup = {chunk.id: chunk for chunk in chunks}

        # Step 4: Build context from retrieved chunks
        context_parts = []
        retrieved_chunks = []

        for chunk_id, score in chunk_results:
            chunk = chunk_lookup.get(chunk_id)
            if chunk:
                context_parts.append(f"[Source: {chunk.document.title}]\n{chunk.text}")
                retrieved_chunks.append(
                    {
                        "chunk_id": chunk.id,
                        "document_id": chunk.document.id,
                        "document_title": chunk.document.title,
                        "score": float(score),
                        "text_preview": chunk.text[:200] + "..."
                        if len(chunk.text) > 200
                        else chunk.text,
                    }
                )

        context = "\n\n".join(context_parts)

        # Step 5: Generate answer using LLM
        logger.info("Generating answer with LLM")
        llm_response: LLMResponse = self.llm_client.generate_with_context(
            question=question,
            context=context,
        )

        total_latency_ms = int((time.time() - start_time) * 1000)

        # Step 6: Save query session
        query_session = QuerySession.objects.create(
            question=question,
            answer=llm_response.content,
            llm_model_name=llm_response.model,
            latency_ms=total_latency_ms,
        )

        # Save retrieved chunks
        for chunk_id, score in chunk_results:
            chunk = chunk_lookup.get(chunk_id)
            if chunk:
                QueryChunk.objects.create(
                    query_session=query_session,
                    document_chunk=chunk,
                    score=float(score),
                )

        # Return response
        return {
            "query_id": query_session.id,
            "answer": llm_response.content,
            "question": question,
            "chunks": retrieved_chunks,
            "model": llm_response.model,
            "latency_ms": total_latency_ms,
            "tokens_used": llm_response.tokens_used,
        }

    def get_query_history(
        self, limit: int = 10, offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Get query history with pagination.

        Args:
            limit: Number of queries to return.
            offset: Offset for pagination.

        Returns:
            List of query session dictionaries.
        """
        queries = QuerySession.objects.all()[offset : offset + limit]

        return [
            {
                "id": query.id,
                "question": query.question,
                "answer": query.answer,
                "model": query.llm_model_name,
                "latency_ms": query.latency_ms,
                "created_at": query.created_at.isoformat(),
                "num_chunks": query.num_chunks_retrieved,
            }
            for query in queries
        ]

    def get_query_detail(self, query_id: int) -> Dict[str, Any]:
        """
        Get detailed information about a query.

        Args:
            query_id: ID of the query session.

        Returns:
            Detailed query information with retrieved chunks.
        """
        query = QuerySession.objects.get(id=query_id)
        retrieved_chunks = (
            QueryChunk.objects.filter(query_session=query)
            .select_related("document_chunk__document")
            .order_by("-score")
        )

        return {
            "id": query.id,
            "question": query.question,
            "answer": query.answer,
            "model": query.llm_model_name,
            "latency_ms": query.latency_ms,
            "created_at": query.created_at.isoformat(),
            "chunks": [
                {
                    "chunk_id": qc.document_chunk.id,
                    "document_id": qc.document_chunk.document.id,
                    "document_title": qc.document_chunk.document.title,
                    "score": qc.score,
                    "text": qc.document_chunk.text,
                    "metadata": qc.document_chunk.metadata,
                }
                for qc in retrieved_chunks
            ],
        }
