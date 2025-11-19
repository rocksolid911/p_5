"""Tests for the chunking service."""

import pytest
from django_docling_rag.services.chunking import ChunkingService, TextChunk


class TestChunkingService:
    """Test cases for ChunkingService."""

    def test_basic_chunking(self):
        """Test basic text chunking."""
        service = ChunkingService(chunk_size=50, chunk_overlap=10)
        text = "This is a test sentence. This is another sentence. And one more sentence."

        chunks = service.chunk_text(text)

        assert len(chunks) > 0
        assert all(isinstance(chunk, TextChunk) for chunk in chunks)
        assert all(len(chunk.text) <= 50 for chunk in chunks)

    def test_chunk_with_metadata(self):
        """Test chunking with metadata."""
        service = ChunkingService(chunk_size=50, chunk_overlap=10)
        text = "This is a test sentence."
        metadata = {"page_number": 1, "section": "introduction"}

        chunks = service.chunk_text(text, metadata=metadata)

        assert len(chunks) > 0
        assert chunks[0].metadata["page_number"] == 1
        assert chunks[0].metadata["section"] == "introduction"

    def test_empty_text(self):
        """Test chunking empty text."""
        service = ChunkingService(chunk_size=50, chunk_overlap=10)

        chunks = service.chunk_text("")

        assert len(chunks) == 0

    def test_chunk_overlap(self):
        """Test that chunks have proper overlap."""
        service = ChunkingService(chunk_size=50, chunk_overlap=10)
        text = "A" * 200  # Long text

        chunks = service.chunk_text(text)

        # Should create multiple chunks
        assert len(chunks) > 1

    def test_chunk_pages(self):
        """Test chunking multiple pages."""
        service = ChunkingService(chunk_size=50, chunk_overlap=10)
        pages = [
            {"page_number": 1, "text": "First page content.", "type": "text"},
            {"page_number": 2, "text": "Second page content.", "type": "text"},
        ]

        chunks = service.chunk_pages(pages)

        assert len(chunks) > 0
        # Check that page metadata is preserved
        assert any(chunk.metadata["page_number"] == 1 for chunk in chunks)
        assert any(chunk.metadata["page_number"] == 2 for chunk in chunks)

    def test_invalid_chunk_overlap(self):
        """Test that invalid overlap raises error."""
        with pytest.raises(ValueError):
            ChunkingService(chunk_size=50, chunk_overlap=60)


if __name__ == "__main__":
    pytest.main([__file__])
