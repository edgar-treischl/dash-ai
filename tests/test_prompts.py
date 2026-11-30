"""Tests for PromptManager and meta-question detection."""

import pytest

from dash_ai.core.prompts import PromptManager


class TestPromptManager:
    """Test PromptManager functionality."""

    def test_system_prompt_contains_self_awareness(self):
        """System prompt should describe what Dash-AI is and can do."""
        pm = PromptManager()
        prompt = pm.system_prompt()
        
        # Should identify itself
        assert "Dash-AI" in prompt
        assert "knowledge assistant" in prompt.lower()
        
        # Should describe capabilities
        assert "retrieval" in prompt.lower() or "answer" in prompt.lower()
        assert "document" in prompt.lower() or "ingest" in prompt.lower()
        
        # Should mention limitations
        assert "limitation" in prompt.lower() or "only" in prompt.lower()

    def test_meta_question_detection(self):
        """Test that meta-questions about the system are detected."""
        pm = PromptManager()
        
        # Positive cases: questions about Dash-AI itself (English)
        english_meta_questions = [
            "What are you?",
            "Who are you?",
            "What can you do?",
            "What is Dash-AI?",
            "What are your capabilities?",
            "What are your limitations?",
            "Do you need internet?",
            "Are you online or offline?",
            "What languages do you support?",
            "How do you answer questions?",
            "What is a RAG system?",
        ]
        
        # Positive cases: German meta-questions (NEW)
        german_meta_questions = [
            "Wer bist du?",
            "Was bist du?",
            "Was kannst du tun?",
            "Erkläre was du kannst?",
            "Wie funktioniert das?",
            "Welche Sprachen unterstützt du?",
            "Brauchst du Internet?",
        ]
        
        for question in english_meta_questions + german_meta_questions:
            assert pm._is_meta_question(question), f"Failed to detect: {question}"
    
    
    def test_non_meta_question_not_detected(self):
        """Test that regular domain questions are not flagged as meta."""
        pm = PromptManager()
        
        # Negative cases: regular knowledge questions
        regular_questions = [
            "What is the capital of France?",
            "How do I make coffee?",
            "Tell me about the history of Python.",
            "What is machine learning?",
            "Wie macht man Kaffee?",  # German: How do you make coffee?
            "Was ist die Hauptstadt von Frankreich?",  # German: What is the capital of France?
        ]
        
        for question in regular_questions:
            assert not pm._is_meta_question(question), f"Incorrectly flagged as meta: {question}"

    def test_rag_prompt_with_meta_question(self):
        """RAG prompt should indicate when handling a meta-question."""
        pm = PromptManager()
        question = "What can you do?"
        context = "Some context here"
        
        prompt = pm.rag_prompt(question, context)
        
        # Should mention this is a meta-question
        assert "question about me" in prompt.lower() or "about me" in prompt.lower() or "myself" in prompt.lower()

    def test_rag_prompt_with_regular_question(self):
        """RAG prompt should work normally with regular questions."""
        pm = PromptManager()
        question = "What is the capital of France?"
        context = "France is located in Europe. Paris is the capital."
        
        prompt = pm.rag_prompt(question, context)
        
        # Should include the context
        assert "France is located" in prompt
        assert "Paris" in prompt

    def test_rag_prompt_with_history(self):
        """RAG prompt should include conversation history when provided."""
        pm = PromptManager()
        question = "Tell me more."
        context = "Some relevant information."
        history = [
            ("What is Python?", "Python is a programming language."),
            ("When was it created?", "Python was created in 1989."),
        ]
        
        prompt = pm.rag_prompt(question, context, history)
        
        # Should include history
        assert "Python is a programming language" in prompt
        assert "1989" in prompt

    def test_rag_prompt_handles_empty_context(self):
        """RAG prompt should handle empty context gracefully."""
        pm = PromptManager()
        question = "What is Dash-AI?"
        
        prompt = pm.rag_prompt(question, context="")
        
        # Should not crash and should still ask the question
        assert question in prompt

    def test_language_specific_prompt(self):
        """PromptManager should handle language-specific prompts."""
        pm_en = PromptManager("English")
        pm_de = PromptManager("German")
        
        # English prompt
        prompt_en = pm_en.rag_prompt("test", "context")
        assert "English" in prompt_en
        
        # German prompt
        prompt_de = pm_de.rag_prompt("test", "context")
        assert "nur auf Deutsch" in prompt_de

    @pytest.mark.parametrize(
        ("question", "instruction"),
        [
            ("Wer bist du?", "nur auf Deutsch"),
            ("Who are you?", "only in English"),
            ("Python?", "nur auf Deutsch"),
        ],
    )
    def test_language_consistent_across_prompts(self, question, instruction):
        pm = PromptManager("German")
        history = [("Who are you?", "I am Dash-AI. In German: Ich bin Dash-AI.")]
        assert instruction in pm.system_prompt(question)
        assert instruction in pm.rag_prompt(
            question, "Dash-AI is a local knowledge assistant.", history
        )
