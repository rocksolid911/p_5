"""Text chunking service for RAG processing."""

from typing import List, Dict, Any, Optional
import re
from ..conf import get_setting


class TextChunk:
    """
    Represents a chunk of text with metadata.

    Attributes:
        text: The chunk text content.
        metadata: Associated metadata (page, section, etc.).
        index: Sequential index of the chunk.
    """

    def __init__(self, text: str, metadata: Dict[str, Any], index: int):
        self.text = text
        self.metadata = metadata
        self.index = index


class ChunkingService:
    """
    Service for chunking text into smaller passages for embedding.

    Uses configurable chunk size and overlap to split documents
    while preserving context.
    """

    def __init__(
        self,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> None:
        """
        Initialize the chunking service.

        Args:
            chunk_size: Maximum size of each chunk in characters.
            chunk_overlap: Number of overlapping characters between chunks.
        """
        self.chunk_size = chunk_size or get_setting("CHUNK_SIZE", 512)
        self.chunk_overlap = chunk_overlap or get_setting("CHUNK_OVERLAP", 50)

        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("Chunk overlap must be less than chunk size")

    def chunk_text(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> List[TextChunk]:
        """
        Chunk a text into smaller passages.

        Args:
            text: Input text to chunk.
            metadata: Optional metadata to attach to each chunk.

        Returns:
            List of TextChunk objects.
        """
        if not text or not text.strip():
            return []

        metadata = metadata or {}

        # Split text into sentences for better chunk boundaries
        sentences = self._split_into_sentences(text)

        chunks = []
        current_chunk = []
        current_length = 0
        chunk_index = 0

        for sentence in sentences:
            sentence_length = len(sentence)

            # If adding this sentence would exceed chunk_size
            if current_length + sentence_length > self.chunk_size and current_chunk:
                # Create chunk from current sentences
                chunk_text = " ".join(current_chunk)
                chunks.append(
                    TextChunk(
                        text=chunk_text,
                        metadata={**metadata, "chunk_index": chunk_index},
                        index=chunk_index,
                    )
                )
                chunk_index += 1

                # Start new chunk with overlap
                overlap_text = chunk_text[-self.chunk_overlap :]
                overlap_sentences = self._get_overlap_sentences(
                    current_chunk, overlap_text
                )
                current_chunk = overlap_sentences
                current_length = len(" ".join(current_chunk))

            # Add sentence to current chunk
            current_chunk.append(sentence)
            current_length += sentence_length + 1  # +1 for space

        # Add remaining chunk
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            chunks.append(
                TextChunk(
                    text=chunk_text,
                    metadata={**metadata, "chunk_index": chunk_index},
                    index=chunk_index,
                )
            )

        return chunks

    def chunk_pages(
        self,
        pages: List[Dict[str, Any]],
    ) -> List[TextChunk]:
        """
        Chunk a list of pages, preserving page metadata.

        Args:
            pages: List of page dictionaries with 'text' and metadata.

        Returns:
            List of TextChunk objects.
        """
        all_chunks = []
        global_index = 0

        for page in pages:
            page_text = page.get("text", "")
            if not page_text.strip():
                continue

            page_metadata = {
                "page_number": page.get("page_number"),
                "page_type": page.get("type"),
            }

            page_chunks = self.chunk_text(page_text, page_metadata)

            # Update global indices
            for chunk in page_chunks:
                chunk.index = global_index
                chunk.metadata["chunk_index"] = global_index
                all_chunks.append(chunk)
                global_index += 1

        return all_chunks

    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences using regex.

        Args:
            text: Input text.

        Returns:
            List of sentences.
        """
        # Basic sentence splitting on periods, question marks, and exclamation points
        # followed by whitespace
        sentence_pattern = r"(?<=[.!?])\s+"
        sentences = re.split(sentence_pattern, text)

        # Clean up sentences
        sentences = [s.strip() for s in sentences if s.strip()]

        # If no sentences found, split by newlines
        if not sentences:
            sentences = [line.strip() for line in text.split("\n") if line.strip()]

        # If still no sentences, return the whole text as one sentence
        if not sentences:
            sentences = [text]

        return sentences

    def _get_overlap_sentences(
        self, sentences: List[str], overlap_text: str
    ) -> List[str]:
        """
        Get sentences that should be included in the overlap.

        Args:
            sentences: List of sentences from previous chunk.
            overlap_text: Text to use for overlap.

        Returns:
            List of sentences for overlap.
        """
        if not overlap_text:
            return []

        # Find sentences that fit within overlap length
        overlap_sentences = []
        overlap_length = 0

        for sentence in reversed(sentences):
            if overlap_length + len(sentence) <= len(overlap_text):
                overlap_sentences.insert(0, sentence)
                overlap_length += len(sentence) + 1
            else:
                break

        return overlap_sentences

    def chunk_document_by_tokens(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
        max_tokens: Optional[int] = None,
    ) -> List[TextChunk]:
        """
        Chunk text by token count instead of character count.

        Requires tiktoken library for accurate token counting.

        Args:
            text: Input text to chunk.
            metadata: Optional metadata to attach to each chunk.
            max_tokens: Maximum tokens per chunk.

        Returns:
            List of TextChunk objects.
        """
        try:
            import tiktoken

            encoding = tiktoken.get_encoding("cl100k_base")
        except ImportError:
            # Fall back to character-based chunking
            return self.chunk_text(text, metadata)

        if max_tokens is None:
            # Approximate tokens from character chunk size
            max_tokens = self.chunk_size // 4

        metadata = metadata or {}
        sentences = self._split_into_sentences(text)

        chunks = []
        current_chunk = []
        current_tokens = 0
        chunk_index = 0

        for sentence in sentences:
            sentence_tokens = len(encoding.encode(sentence))

            if current_tokens + sentence_tokens > max_tokens and current_chunk:
                # Create chunk
                chunk_text = " ".join(current_chunk)
                chunks.append(
                    TextChunk(
                        text=chunk_text,
                        metadata={
                            **metadata,
                            "chunk_index": chunk_index,
                            "token_count": current_tokens,
                        },
                        index=chunk_index,
                    )
                )
                chunk_index += 1

                # Start new chunk
                current_chunk = []
                current_tokens = 0

            current_chunk.append(sentence)
            current_tokens += sentence_tokens

        # Add remaining chunk
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            chunks.append(
                TextChunk(
                    text=chunk_text,
                    metadata={
                        **metadata,
                        "chunk_index": chunk_index,
                        "token_count": current_tokens,
                    },
                    index=chunk_index,
                )
            )

        return chunks
