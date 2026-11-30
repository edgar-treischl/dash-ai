"""Centralized prompt templates."""

from typing import Iterable, Tuple

from dash_ai.core.language_detection import detect_language, get_language_instruction


class PromptManager:
    """Build system prompts and RAG prompts from one place."""

    # System context: what Dash-AI is and what it can do
    SYSTEM_CONTEXT = """You are Dash-AI, a local-first knowledge assistant. Here's what you are and what you can do:

**What you are:**
- A retrieval-augmented generation (RAG) system built for local knowledge management
- Powered by local language models (Ollama) with no cloud dependencies
- Designed to answer questions based on user-provided documents (Markdown, etc.)

**What you can do:**
- Answer questions using ingested knowledge documents
- Provide source references for all answers
- Understand context and conversation history
- Support multilingual queries (English, German, etc.)
- Cite specific sections from your knowledge base

**Your limitations:**
- You can only answer questions covered by ingested documents
- You don't have access to the internet or external knowledge
- You operate entirely locally on the user's machine"""

    def __init__(self, language: str = "English") -> None:
        self.language = language

    def language_for(self, question: str) -> str:
        detected_language = detect_language(question)
        return self.language if detected_language == "Unknown" else detected_language

    def system_prompt(self, question: str | None = None) -> str:
        language = self.language if question is None else self.language_for(question)
        return (
            f"{self.SYSTEM_CONTEXT}\n\n"
            "Answer concisely using only the provided documents. When you don't have information, "
            "clearly state that you need more documents to answer. For meta-questions about yourself, "
            "use the context above.\n\n"
            f"{get_language_instruction(language)}"
        )

    def rag_prompt(
        self,
        question: str,
        context: str,
        history: Iterable[Tuple[str, str]] = (),
    ) -> str:
        language_instruction = get_language_instruction(self.language_for(question))
        
        history_text = "\n".join(
            f"User: {previous_question}\nAssistant: {previous_answer}"
            for previous_question, previous_answer in history
        )

        parts = []
        if history_text:
            parts.append(f"Conversation history:\n{history_text}")
        
        # Check if this is a meta-question about the system
        if self._is_meta_question(question):
            parts.append(
                "This is a question about me (Dash-AI) or my capabilities. "
                "Use the system context provided to answer this directly."
            )
        
        if context:  # Only add context if available
            parts.append(f"Based on the following information:\n{context}")
        
        parts.append(
            f"{language_instruction}\n"
            f"Use the information above and preserve source-specific details:\n{question}"
        )
        return "\n\n".join(parts)

    def _is_meta_question(self, question: str) -> bool:
        """Detect if the question is about Dash-AI itself.
        
        Args:
            question: User's question
            
        Returns:
            True if the question asks about the system, capabilities, or what it is
        """
        # English meta-keywords
        meta_keywords = {
            "who are you",
            "what are you",
            "what can you do",
            "what can i do",
            "what is dash-ai",
            "what can dash-ai do",
            "your capabilities",
            "your limitations",
            "what can i use you for",
            "how does this work",
            "what is a rag",
            "what is retrieval",
            "how do you answer",
            "what languages do you support",
            "are you online",
            "do you need internet",
            "cloud",
            "local",
            "offline",
            # Additional flexible keywords
            "what can you",
            "can you do",
            "can i do",
            "explain what you",
            "explain what you can",
            "tell me about you",
            "describe yourself",
            "describe what you",
            "how do i use",
            "how to use",
        }
        
        # German meta-keywords
        german_keywords = {
            "wer bist du",
            "was bist du",
            "was kannst du",
            "was kann ich",
            "was ist dash-ai",
            "deine fähigkeiten",
            "deine limits",
            "deine limitierungen",
            "funktioniert das",
            "wie funktioniert das",
            "was ist rag",
            "was ist retrieval",
            "wie beantwortest du",
            "welche sprachen",
            "bist du online",
            "brauchst du internet",
            "brauchst du das internet",
            "kannst du",
            "kann ich",
            "erkläre",
            "erklär",
            "beschreib dich",
            "beschreiben sie sich",
        }
        
        question_lower = question.lower().strip()
        
        # Check English keywords
        if any(keyword in question_lower for keyword in meta_keywords):
            return True
        
        # Check German keywords
        if any(keyword in question_lower for keyword in german_keywords):
            return True
        
        return False
