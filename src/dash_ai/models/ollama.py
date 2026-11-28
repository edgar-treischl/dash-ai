"""Ollama language model integration."""

import json
import time
from typing import Iterator, Optional

import requests

from dash_ai.core.errors import ModelError
from dash_ai.core.interfaces import ModelInterface


class OllamaModel(ModelInterface):
    """Interface to Ollama language models."""

    def __init__(
        self,
        host: str,
        model: str,
        timeout: int = 30,
        max_retries: int = 3,
        temperature: float = 0.7,
        top_p: float = 0.9,
        num_ctx: int = 4096,
    ):
        """Initialize Ollama model interface.

        Args:
            host: Ollama API host (e.g., http://localhost:11434)
            model: Model name (e.g., mistral)
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries on failure

        Raises:
            ModelError: If Ollama is not accessible
        """
        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.temperature = temperature
        self.top_p = top_p
        self.num_ctx = num_ctx

        # Verify connection on init
        self._verify_connection()

    def _verify_connection(self) -> None:
        """Verify Ollama is running and model is available.

        Raises:
            ModelError: If Ollama not accessible or model not found
        """
        try:
            response = requests.get(
                f"{self.host}/api/tags",
                timeout=self.timeout,
            )
            response.raise_for_status()

            tags = response.json().get("models", [])
            model_names = [m["name"].split(":")[0] for m in tags]

            if self.model not in model_names:
                raise ModelError(
                    f"Model '{self.model}' not found in Ollama.",
                    suggestion=f"Run 'ollama pull {self.model}' or "
                    f"check available: {', '.join(model_names)}",
                )
        except requests.exceptions.ConnectionError:
            raise ModelError(
                f"Cannot connect to Ollama at {self.host}",
                suggestion="Start Ollama with 'ollama serve'",
            )
        except requests.exceptions.Timeout:
            raise ModelError(
                f"Ollama connection timed out at {self.host} "
                f"(timeout: {self.timeout}s)",
                suggestion="Check Ollama is responding, increase timeout if needed",
            )

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """Generate response from prompt with retry logic.

        Args:
            prompt: Input prompt

        Returns:
            Generated response text

        Raises:
            ModelError: If generation fails after retries
        """
        last_error = None

        for attempt in range(self.max_retries):
            try:
                response = self._make_request(prompt, system_prompt)
                return response
            except (requests.exceptions.RequestException, ModelError) as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    # Exponential backoff: 1s, 2s, 4s
                    wait_time = 2 ** attempt
                    time.sleep(wait_time)
                continue

        raise ModelError(
            f"Failed to generate response after {self.max_retries} attempts",
            suggestion="Check Ollama is running and model is available",
        )

    def _make_request(
        self, prompt: str, system_prompt: str | None = None
    ) -> str:
        """Make single request to Ollama API.

        Args:
            prompt: Input prompt

        Returns:
            Generated response

        Raises:
            ModelError: On API error or network error
        """
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.temperature,
                    "top_p": self.top_p,
                    "num_ctx": self.num_ctx,
                },
            }
            if system_prompt:
                payload["system"] = system_prompt

            response = requests.post(
                f"{self.host}/api/generate",
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()

            data = response.json()
            if "response" not in data:
                raise ModelError(
                    f"Invalid response from Ollama",
                    suggestion="Check Ollama logs for errors",
                )

            return data["response"].strip()

        except requests.exceptions.Timeout:
            raise ModelError(
                f"Ollama request timed out (timeout: {self.timeout}s)",
                suggestion="Try with longer timeout or check Ollama performance",
            )
        except requests.exceptions.ConnectionError:
            raise ModelError(
                "Connection error: Cannot reach Ollama",
                suggestion="Check Ollama is running with 'ollama serve'",
            )
        except requests.exceptions.HTTPError:
            raise ModelError(
                f"Ollama HTTP error {response.status_code}",
                suggestion="Check Ollama logs for details",
            )

    def get_model_name(self) -> str:
        """Return model identifier.

        Returns:
            Model name
        """
        return self.model

    def generate_stream(
        self, prompt: str, system_prompt: str | None = None
    ) -> Iterator[str]:
        """Stream generated text chunks from Ollama."""
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": self.temperature,
                "top_p": self.top_p,
                "num_ctx": self.num_ctx,
            },
        }
        if system_prompt:
            payload["system"] = system_prompt

        try:
            response = requests.post(
                f"{self.host}/api/generate",
                json=payload,
                timeout=self.timeout,
                stream=True,
            )
            response.raise_for_status()
            for line in response.iter_lines(decode_unicode=True):
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ModelError(
                        "Ollama returned an invalid streaming response",
                        suggestion="Check Ollama logs for errors",
                    ) from exc
                if "error" in event:
                    raise ModelError(
                        f"Ollama streaming error: {event['error']}",
                        suggestion="Check the model name and Ollama logs",
                    )
                chunk = event.get("response")
                if chunk:
                    yield chunk
        except requests.exceptions.Timeout:
            raise ModelError(
                f"Ollama streaming timed out (timeout: {self.timeout}s)",
                suggestion="Try with a longer timeout or check Ollama performance",
            )
        except requests.exceptions.ConnectionError:
            raise ModelError(
                "Connection error: Cannot reach Ollama",
                suggestion="Check Ollama is running with 'ollama serve'",
            )
