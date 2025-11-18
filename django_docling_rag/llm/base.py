"""Base LLM client abstraction."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """
    Represents a response from an LLM.

    Attributes:
        content: The generated text response.
        model: Name of the model used.
        tokens_used: Number of tokens consumed.
        latency_ms: Response latency in milliseconds.
        metadata: Additional response metadata.
    """

    content: str
    model: str
    tokens_used: int = 0
    latency_ms: int = 0
    metadata: Dict[str, Any] = None

    def __post_init__(self) -> None:
        """Initialize metadata if None."""
        if self.metadata is None:
            self.metadata = {}


class BaseLLMClient(ABC):
    """
    Abstract base class for LLM clients.

    Subclasses should implement the generate method to integrate
    with different LLM providers (OpenAI, Anthropic, local models, etc.).
    """

    def __init__(
        self,
        model_name: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        timeout: int = 30,
    ) -> None:
        """
        Initialize the LLM client.

        Args:
            model_name: Name of the model to use.
            temperature: Sampling temperature (0-1).
            max_tokens: Maximum tokens to generate.
            timeout: Request timeout in seconds.
        """
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Generate a response from the LLM.

        Args:
            prompt: The user prompt/question.
            system_prompt: Optional system prompt for context.
            **kwargs: Additional provider-specific parameters.

        Returns:
            LLMResponse object with generated content.

        Raises:
            Exception: If generation fails.
        """
        pass

    @abstractmethod
    def generate_with_context(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Generate a response using provided context (for RAG).

        Args:
            question: The user's question.
            context: Retrieved context to ground the answer.
            system_prompt: Optional system prompt.
            **kwargs: Additional provider-specific parameters.

        Returns:
            LLMResponse object with generated content.

        Raises:
            Exception: If generation fails.
        """
        pass

    def _build_rag_prompt(self, question: str, context: str) -> str:
        """
        Build a RAG-style prompt combining question and context.

        Args:
            question: User's question.
            context: Retrieved context.

        Returns:
            Formatted prompt string.
        """
        return f"""Based on the following context, please answer the question.

Context:
{context}

Question: {question}

Answer: Provide a detailed answer based solely on the context provided. If the context doesn't contain enough information to answer the question, say so."""

    def validate_config(self) -> None:
        """
        Validate client configuration.

        Raises:
            ValueError: If configuration is invalid.
        """
        if self.temperature < 0 or self.temperature > 1:
            raise ValueError("Temperature must be between 0 and 1")

        if self.max_tokens <= 0:
            raise ValueError("max_tokens must be positive")

        if self.timeout <= 0:
            raise ValueError("timeout must be positive")
