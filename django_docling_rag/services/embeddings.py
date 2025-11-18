"""PostgresML-based embedding service for vector operations."""

from typing import List, Optional, Tuple
import json
from django.db import connection
from ..conf import get_setting


class EmbeddingService:
    """
    Service for generating and querying embeddings using PostgresML.

    This service provides methods to:
    - Generate embeddings for text using PostgresML
    - Perform similarity search over stored embeddings
    - Manage vector operations
    """

    def __init__(self) -> None:
        """Initialize the embedding service."""
        self.model_name = get_setting("EMBEDDING_MODEL", "text-embedding-3-small")
        self.dimension = get_setting("EMBEDDING_DIMENSION", 1536)
        self.database_alias = get_setting("PGML_DATABASE_ALIAS", "default")

    def ensure_pgml_extension(self) -> None:
        """
        Ensure PostgresML extension is installed.

        Raises:
            RuntimeError: If extension cannot be created.
        """
        with connection.cursor() as cursor:
            try:
                cursor.execute("CREATE EXTENSION IF NOT EXISTS pgml;")
            except Exception as e:
                raise RuntimeError(f"Failed to create pgml extension: {e}")

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate an embedding vector for the given text using PostgresML.

        Args:
            text: Input text to embed.

        Returns:
            List of floats representing the embedding vector.

        Raises:
            ValueError: If text is empty or embedding generation fails.
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        with connection.cursor() as cursor:
            # Use PostgresML's embedding function
            # Note: This is a simplified version. In production, you might need
            # to configure the model through PostgresML's model management
            query = """
                SELECT pgml.embed(
                    %s,
                    %s
                )::text;
            """
            try:
                cursor.execute(query, [self.model_name, text])
                result = cursor.fetchone()
                if result and result[0]:
                    # Parse the PostgreSQL array format to Python list
                    embedding = json.loads(result[0])
                    return embedding
                else:
                    raise ValueError("No embedding returned from PostgresML")
            except Exception as e:
                raise ValueError(f"Failed to generate embedding: {e}")

    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batch.

        Args:
            texts: List of texts to embed.

        Returns:
            List of embedding vectors.
        """
        embeddings = []
        for text in texts:
            embedding = self.generate_embedding(text)
            embeddings.append(embedding)
        return embeddings

    def similarity_search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        document_ids: Optional[List[int]] = None,
        threshold: Optional[float] = None,
    ) -> List[Tuple[int, float]]:
        """
        Perform similarity search using PostgresML vector operations.

        Args:
            query_embedding: Query vector to search for.
            top_k: Number of top results to return.
            document_ids: Optional list of document IDs to filter by.
            threshold: Optional similarity threshold (0-1).

        Returns:
            List of tuples (chunk_id, similarity_score).
        """
        if threshold is None:
            threshold = get_setting("SIMILARITY_THRESHOLD", 0.7)

        # Convert embedding to PostgreSQL array format
        embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"

        # Build the query
        query = """
            SELECT
                id,
                1 - (embedding::vector <=> %s::vector) as similarity
            FROM django_docling_rag_documentchunk
            WHERE embedding IS NOT NULL
        """
        params = [embedding_str]

        # Add document filter if provided
        if document_ids:
            placeholders = ",".join(["%s"] * len(document_ids))
            query += f" AND document_id IN ({placeholders})"
            params.extend(document_ids)

        # Add similarity threshold
        query += " AND (1 - (embedding::vector <=> %s::vector)) >= %s"
        params.extend([embedding_str, threshold])

        # Order by similarity and limit
        query += " ORDER BY similarity DESC LIMIT %s"
        params.append(top_k)

        with connection.cursor() as cursor:
            cursor.execute(query, params)
            results = cursor.fetchall()
            return [(row[0], row[1]) for row in results]

    def store_embedding(self, chunk_id: int, embedding: List[float]) -> None:
        """
        Store an embedding vector for a document chunk.

        Args:
            chunk_id: ID of the DocumentChunk.
            embedding: Embedding vector to store.
        """
        # Convert to PostgreSQL vector format
        embedding_str = "[" + ",".join(map(str, embedding)) + "]"

        with connection.cursor() as cursor:
            query = """
                UPDATE django_docling_rag_documentchunk
                SET embedding = %s::vector
                WHERE id = %s
            """
            cursor.execute(query, [embedding_str, chunk_id])

    def create_vector_index(self) -> None:
        """
        Create an index on the embedding column for faster similarity search.

        This uses PostgreSQL's vector index (ivfflat or hnsw).
        """
        with connection.cursor() as cursor:
            # Create ivfflat index for faster similarity search
            try:
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS documentchunk_embedding_idx
                    ON django_docling_rag_documentchunk
                    USING ivfflat (embedding vector_cosine_ops)
                    WITH (lists = 100);
                """)
            except Exception as e:
                # Fall back to simpler index if ivfflat not available
                print(f"Warning: Could not create ivfflat index: {e}")
                try:
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS documentchunk_embedding_idx
                        ON django_docling_rag_documentchunk (embedding);
                    """)
                except Exception as e2:
                    print(f"Warning: Could not create index: {e2}")

    def cosine_similarity(
        self, embedding1: List[float], embedding2: List[float]
    ) -> float:
        """
        Calculate cosine similarity between two embeddings.

        Args:
            embedding1: First embedding vector.
            embedding2: Second embedding vector.

        Returns:
            Cosine similarity score (0-1).
        """
        import math

        dot_product = sum(a * b for a, b in zip(embedding1, embedding2))
        magnitude1 = math.sqrt(sum(a * a for a in embedding1))
        magnitude2 = math.sqrt(sum(b * b for b in embedding2))

        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0

        return dot_product / (magnitude1 * magnitude2)
