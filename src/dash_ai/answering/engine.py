"""Question-answering engine combining retrieval and generation."""

from typing import Iterable, Iterator, List, Tuple

from dash_ai.core.config import Config
from dash_ai.core.interfaces import Document, ModelInterface, RetrievalInterface
from dash_ai.core.prompts import PromptManager


class AnsweringEngine:
    """Orchestrate document retrieval and model generation for Q&A."""

    def __init__(
        self,
        retriever: RetrievalInterface,
        model: ModelInterface,
        config: Config | None = None,
        prompt_manager: PromptManager | None = None,
        history: Iterable[Tuple[str, str]] | None = None,
    ):
        """Initialize answering engine.

        Args:
            retriever: Retrieval backend for finding relevant documents
            model: Language model for generating answers
            config: Optional configuration for language settings
        """
        self.retriever = retriever
        self.model = model
        self.config = config or Config()
        self.language = self.config.get("app", "language") or "English"
        self.prompt_manager = prompt_manager or PromptManager(self.language)
        self.history = list(history or [])

    def answer(self, question: str, top_k: int = 5) -> Tuple[str, List[Document]]:
        """Answer a question using RAG (retrieval-augmented generation).

        Args:
            question: User question
            top_k: Maximum documents to retrieve

        Returns:
            Tuple of (answer_text, source_documents)
        """
        # Check if this is a meta-question - prioritize system documents
        is_meta = self.prompt_manager._is_meta_question(question)
        
        # Retrieve relevant documents
        results = self.retriever.retrieve(question, top_k=top_k)
        
        # For meta-questions, prioritize system documents (About Dash-AI)
        if is_meta and results:
            results = self._prioritize_system_docs(results)

        if not results:
            # Check if this is a meta-question about Dash-AI itself
            if is_meta:
                # Answer meta-questions using system context
                prompt = self.prompt_manager.rag_prompt(question, context="")
                response = self.model.generate(
                    prompt,
                    system_prompt=self.prompt_manager.system_prompt(question),
                )
                return response, []
            
            # Provide language-appropriate fallback message
            detected_language = self.prompt_manager.language_for(question)
            if detected_language == "German":
                fallback = "Ich konnte keine relevanten Informationen finden, um deine Frage zu beantworten."
            else:
                fallback = "I couldn't find any relevant information to answer your question."
            return (
                fallback,
                [],
            )

        # Extract documents and build context
        source_docs = [doc for doc, _ in results]
        context = self._build_context(source_docs)

        # Build RAG prompt
        prompt = self._build_prompt(question, context)

        # Generate answer
        response = self.model.generate(
            prompt,
            system_prompt=self.prompt_manager.system_prompt(question),
        )

        # Format answer with sources
        formatted_answer = self._format_answer(response, source_docs)

        self.history.append((question, response))
        return formatted_answer, source_docs

    def answer_stream(
        self, question: str, top_k: int = 5
    ) -> Tuple[Iterator[str], List[Document]]:
        """Retrieve context and stream an answer."""
        # Check if this is a meta-question - prioritize system documents
        is_meta = self.prompt_manager._is_meta_question(question)
        
        results = self.retriever.retrieve(question, top_k=top_k)
        
        # For meta-questions, prioritize system documents
        if is_meta and results:
            results = self._prioritize_system_docs(results)
        
        if not results:
            # Check if this is a meta-question about Dash-AI itself
            if is_meta:
                # Answer meta-questions using system context
                prompt = self.prompt_manager.rag_prompt(question, context="")
                chunks = self.model.generate_stream(
                    prompt, system_prompt=self.prompt_manager.system_prompt(question)
                )
                return chunks, []
            
            # Provide language-appropriate fallback message
            detected_language = self.prompt_manager.language_for(question)
            if detected_language == "German":
                fallback = "Ich konnte keine relevanten Informationen finden, um deine Frage zu beantworten."
            else:
                fallback = "I couldn't find any relevant information to answer your question."
            return iter([fallback]), []

        source_docs = [doc for doc, _ in results]
        prompt = self._build_prompt(question, self._build_context(source_docs))
        chunks = self.model.generate_stream(
            prompt, system_prompt=self.prompt_manager.system_prompt(question)
        )
        return chunks, source_docs

    def _build_context(self, documents: List[Document]) -> str:
        """Build context string from retrieved documents.

        Args:
            documents: List of relevant documents

        Returns:
            Formatted context string
        """
        context_parts = []
        for doc in documents:
            context_parts.append(f"[{doc.source}]\n{doc.content}")

        return "\n\n---\n\n".join(context_parts)

    def _build_prompt(self, question: str, context: str) -> str:
        """Build RAG prompt for the model.

        Args:
            question: User question
            context: Retrieved document context

        Returns:
            Formatted prompt
        """
        return self.prompt_manager.rag_prompt(
            question,
            context,
            history=self.history,
        )

    def _format_answer(self, answer: str, documents: List[Document]) -> str:
        """Format answer with source references.

        Args:
            answer: Generated answer text
            documents: Source documents

        Returns:
            Formatted answer with sources
        """
        formatted = f"Answer: {answer}\n\nSources:\n"

        for doc in documents:
            chunk_idx = doc.metadata.get("chunk_index", 0)
            formatted += f"- {doc.source} (chunk {chunk_idx})\n"

        return formatted

    def _prioritize_system_docs(
        self, results: List[Tuple[Document, float]]
    ) -> List[Tuple[Document, float]]:
        """Prioritize system documents (About Dash-AI) for meta-questions.

        Args:
            results: List of (Document, score) tuples

        Returns:
            Reordered results with system docs first
        """
        system_docs = []
        other_docs = []

        for doc, score in results:
            # Check if this is a system document
            if "about" in doc.source.lower() or "dashain" in doc.source.lower():
                system_docs.append((doc, score))
            else:
                other_docs.append((doc, score))

        # Return system docs first, then others
        return system_docs + other_docs

        return formatted
