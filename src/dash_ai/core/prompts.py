"""Centralized prompt templates."""

from typing import Iterable, Tuple


class PromptManager:
    """Build system prompts and RAG prompts from one place."""

    def __init__(self, language: str = "English") -> None:
        self.language = language

    def system_prompt(self) -> str:
        return (
            "You are a concise knowledge assistant. Answer only from the provided "
            "documents. If the documents do not contain the answer, say that clearly."
        )

    def rag_prompt(
        self,
        question: str,
        context: str,
        history: Iterable[Tuple[str, str]] = (),
    ) -> str:
        history_text = "\n".join(
            f"User: {previous_question}\nAssistant: {previous_answer}"
            for previous_question, previous_answer in history
        )

        parts = []
        if history_text:
            parts.append(f"Conversation history:\n{history_text}")
        parts.append(f"Based on the following information:\n{context}")
        parts.append(
            f"Answer this question in {self.language}: "
            f"Use the information above and preserve source-specific details:\n{question}"
        )
        return "\n\n".join(parts)
