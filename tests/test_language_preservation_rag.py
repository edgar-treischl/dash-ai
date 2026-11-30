"""Integration tests for language preservation in RAG."""

import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from dash_ai.app import App
from dash_ai.core.interfaces import Document
from dash_ai.core.language_detection import detect_language
from dash_ai.core.prompts import PromptManager


class TestLanguagePreservationRAG:
    """Test that RAG preserves language from input to output."""

    @pytest.mark.parametrize("stream", [False, True])
    @pytest.mark.parametrize("with_documents", [False, True])
    def test_german_only_instruction_reaches_model(self, stream, with_documents):
        from dash_ai.answering.engine import AnsweringEngine

        retriever = Mock()
        document = Document(
            id="about",
            title="About",
            content="I am Dash-AI.",
            source="about.md",
            format="markdown",
            metadata={},
        )
        retriever.retrieve.return_value = [(document, 1.0)] if with_documents else []
        model = Mock()
        model.generate.return_value = "Ich bin Dash-AI."
        model.generate_stream.return_value = iter(["Ich bin Dash-AI."])
        engine = AnsweringEngine(retriever, model)
        if stream:
            chunks, _ = engine.answer_stream("Wer bist du?")
            assert "".join(chunks) == "Ich bin Dash-AI."
            call = model.generate_stream.call_args
        else:
            engine.answer("Wer bist du?")
            call = model.generate.call_args
        assert "nur auf Deutsch" in call.args[0]
        assert "keine englische Übersetzung" in call.kwargs["system_prompt"]

    @pytest.mark.parametrize("stream", [False, True])
    def test_ambiguous_question_uses_configured_fallback(self, stream):
        from dash_ai.answering.engine import AnsweringEngine

        retriever = Mock()
        retriever.retrieve.return_value = []
        model = Mock()
        engine = AnsweringEngine(
            retriever, model, prompt_manager=PromptManager("German")
        )
        if stream:
            chunks, sources = engine.answer_stream("Python?")
            answer = "".join(chunks)
        else:
            answer, sources = engine.answer("Python?")
        assert "konnte keine relevanten Informationen finden" in answer
        assert sources == []
        model.generate.assert_not_called()
        model.generate_stream.assert_not_called()

    def test_german_question_preserves_language(self):
        """Test that a German question is answered in German."""
        pm = PromptManager("English")  # Default to English
        
        # German question
        question = "Wer hat dich gebaut?"
        context = "Dash-AI wurde von Entwicklern gebaut."
        
        prompt = pm.rag_prompt(question, context)
        
        # Should contain German language instruction
        assert "Antworte auf Deutsch" in prompt or "Deutsch" in prompt
        assert question in prompt
        
    def test_english_question_uses_english_instruction(self):
        """Test that an English question is answered in English."""
        pm = PromptManager("English")
        
        question = "Who built you?"
        context = "Dash-AI was built by developers."
        
        prompt = pm.rag_prompt(question, context)
        
        # Should contain English language instruction
        assert "Answer in English" in prompt
        assert question in prompt
        
    def test_no_results_german_fallback(self):
        """Test that when no results are found, German fallback is used for German questions."""
        from dash_ai.answering.engine import AnsweringEngine
        
        # Create mocks
        mock_retriever = Mock()
        mock_retriever.retrieve.return_value = []  # No results
        
        mock_model = Mock()
        mock_model.generate.return_value = "Mocked response"
        
        engine = AnsweringEngine(mock_retriever, mock_model)
        
        # German question with no results should return German fallback
        answer, sources = engine.answer("Wer hat dich gebaut?")
        
        # Should contain German fallback message
        assert "konnte keine relevanten Informationen finden" in answer
        assert len(sources) == 0
                        
    def test_language_detection_in_app_flow(self):
        """Test language detection works in the full app flow."""
        # Test German detection
        german_q = "Wie funktioniert dein System?"
        assert detect_language(german_q) == "German"
        
        # Test English detection
        english_q = "How does your system work?"
        assert detect_language(english_q) == "English"
        
    def test_prompt_manager_uses_detected_language(self):
        """Test that PromptManager respects dynamically detected language."""
        pm = PromptManager("English")
        
        # Test with German question
        german_prompt = pm.rag_prompt(
            "Wie heißt du?",
            "Ich bin Dash-AI"
        )
        assert "Antworte auf Deutsch" in german_prompt
        
        # Test with English question
        english_prompt = pm.rag_prompt(
            "What is your name?",
            "I am Dash-AI"
        )
        assert "Answer in English" in english_prompt


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
