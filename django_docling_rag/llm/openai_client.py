"""OpenAI LLM client implementation."""

import os
import time
from typing import Optional, Any
import logging

from .base import BaseLLMClient, LLMResponse

logger = logging.getLogger(__name__)


class OpenAIClient(BaseLLMClient):
    """
    LLM client for OpenAI's API.

    Supports GPT-4, GPT-3.5, and compatible APIs.
    """

    def __init__(
        self,
        model_name: str = "gpt-4o-mini",
        temperature: float = 0.7,
        max_tokens: int = 1000,
        timeout: int = 30,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
    ) -> None:
        """
        Initialize OpenAI client.

        Args:
            model_name: OpenAI model name (e.g., 'gpt-4', 'gpt-3.5-turbo').
            temperature: Sampling temperature.
            max_tokens: Maximum tokens to generate.
            timeout: Request timeout in seconds.
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var).
            api_base: Custom API base URL (optional).
        """
        super().__init__(model_name, temperature, max_tokens, timeout)

        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenAI API key not provided. Set OPENAI_API_KEY environment variable "
                "or pass api_key parameter."
            )

        self.api_base = api_base

        # Initialize OpenAI client
        try:
            from openai import OpenAI

            self.client = OpenAI(
                api_key=self.api_key,
                base_url=self.api_base,
                timeout=self.timeout,
            )
        except ImportError:
            raise ImportError(
                "OpenAI package not installed. Install it with: pip install openai"
            )

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Generate a response from OpenAI.

        Args:
            prompt: User prompt/question.
            system_prompt: Optional system prompt.
            **kwargs: Additional OpenAI API parameters.

        Returns:
            LLMResponse object.

        Raises:
            Exception: If API call fails.
        """
        start_time = time.time()

        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                **{
                    k: v
                    for k, v in kwargs.items()
                    if k not in ["temperature", "max_tokens"]
                },
            )

            latency_ms = int((time.time() - start_time) * 1000)

            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else 0

            return LLMResponse(
                content=content,
                model=self.model_name,
                tokens_used=tokens_used,
                latency_ms=latency_ms,
                metadata={
                    "finish_reason": response.choices[0].finish_reason,
                    "prompt_tokens": (
                        response.usage.prompt_tokens if response.usage else 0
                    ),
                    "completion_tokens": (
                        response.usage.completion_tokens if response.usage else 0
                    ),
                },
            )

        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise Exception(f"Failed to generate response: {e}")

    def generate_with_context(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Generate a RAG response using context.

        Args:
            question: User's question.
            context: Retrieved context for grounding.
            system_prompt: Optional system prompt.
            **kwargs: Additional OpenAI API parameters.

        Returns:
            LLMResponse object.
        """
        if system_prompt is None:
            system_prompt = (
                "You are a helpful assistant that answers questions based on "
                "the provided context. Only use information from the context "
                "to answer questions. If the context doesn't contain enough "
                "information, say so clearly."
            )

        # Build RAG prompt
        rag_prompt = self._build_rag_prompt(question, context)

        return self.generate(rag_prompt, system_prompt=system_prompt, **kwargs)

    def stream_generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs: Any,
    ):
        """
        Generate a streaming response from OpenAI.

        Args:
            prompt: User prompt/question.
            system_prompt: Optional system prompt.
            **kwargs: Additional OpenAI API parameters.

        Yields:
            String chunks of the response.
        """
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        try:
            stream = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                stream=True,
                **{
                    k: v
                    for k, v in kwargs.items()
                    if k not in ["temperature", "max_tokens", "stream"]
                },
            )

            for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"OpenAI streaming error: {e}")
            raise Exception(f"Failed to stream response: {e}")
