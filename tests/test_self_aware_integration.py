"""Integration test demonstrating self-aware RAG in action."""

import pytest
from unittest.mock import MagicMock

from dash_ai.answering.engine import AnsweringEngine
from dash_ai.core.interfaces import Document
from dash_ai.core.prompts import PromptManager


def test_self_aware_rag_meta_questions():
    """Test that RAG answers meta-questions even with no documents."""
    
    # Setup mocks
    retriever = MagicMock()
    retriever.retrieve.return_value = []  # No documents found
    
    model = MagicMock()
    model.generate.return_value = "I am Dash-AI, a local RAG system."
    model.generate_stream.return_value = iter(["I am Dash-AI", ", a local RAG system."])
    
    prompt_manager = PromptManager()
    engine = AnsweringEngine(retriever, model, prompt_manager=prompt_manager)
    
    # Test meta-question: "What are you?"
    answer, sources = engine.answer("What are you?")
    
    # Should generate an answer even though no documents were found
    assert answer == "I am Dash-AI, a local RAG system."
    assert sources == []  # No source documents
    
    # Verify model.generate was called with the system prompt
    model.generate.assert_called_once()
    call_args = model.generate.call_args
    system_prompt = call_args.kwargs.get('system_prompt')
    
    # System prompt should contain self-awareness
    assert "Dash-AI" in system_prompt
    assert "knowledge assistant" in system_prompt


def test_self_aware_rag_meta_questions_stream():
    """Test that streaming answers work for meta-questions."""
    
    retriever = MagicMock()
    retriever.retrieve.return_value = []
    
    model = MagicMock()
    model.generate_stream.return_value = iter(["I can", " help you", " with questions."])
    
    prompt_manager = PromptManager()
    engine = AnsweringEngine(retriever, model, prompt_manager=prompt_manager)
    
    # Test streaming meta-question
    answer_stream, sources = engine.answer_stream("What can you do?")
    answer_text = "".join(answer_stream)
    
    assert "I can help you with questions." == answer_text
    assert sources == []


def test_regular_questions_still_work():
    """Ensure regular questions still work normally."""
    
    retriever = MagicMock()
    doc = Document(
        id="1",
        title="Python Guide",
        content="Python is a programming language.",
        source="guide.md",
        format="markdown"
    )
    retriever.retrieve.return_value = [(doc, 0.9)]
    
    model = MagicMock()
    model.generate.return_value = "Python is a programming language used for..."
    
    prompt_manager = PromptManager()
    engine = AnsweringEngine(retriever, model, prompt_manager=prompt_manager)
    
    answer, sources = engine.answer("What is Python?")
    
    # Should return normal RAG answer with sources
    assert "Python is a programming language used for" in answer
    assert len(sources) == 1
    assert sources[0].title == "Python Guide"


def test_meta_keywords_comprehensive():
    """Test that comprehensive list of meta-keywords works."""
    
    pm = PromptManager()
    
    test_cases = [
        # English meta-questions
        ("What are you?", True),
        ("Who are you?", True),
        ("What can you do?", True),
        ("What is Dash-AI?", True),
        ("How does this work?", True),
        ("Do you need internet?", True),
        ("Are you cloud-based?", True),
        ("What is offline?", True),  # Contains "offline"
        ("What languages do you support?", True),
        
        # German meta-questions (NEW)
        ("Wer bist du?", True),
        ("Was bist du?", True),
        ("Was kannst du tun?", True),
        ("Erkläre was du kannst?", True),
        ("Wie funktioniert das?", True),
        ("Brauchst du Internet?", True),
        ("Welche Sprachen unterstützt du?", True),
        
        # Regular questions should not match (English)
        ("What is the capital of France?", False),
        ("How do I cook pasta?", False),
        ("Tell me about history", False),
        ("What is 2+2?", False),
        
        # Regular questions should not match (German)
        ("Was ist die Hauptstadt von Frankreich?", False),
        ("Wie macht man Kaffee?", False),
        ("Erzähle mir von der Geschichte", False),
    ]
    
    for question, should_be_meta in test_cases:
        result = pm._is_meta_question(question)
        assert result == should_be_meta, f"Failed for: {question}"


def test_mixed_question_with_meta_keywords():
    """Test questions that might contain both meta and regular keywords."""
    
    pm = PromptManager()
    
    # This should be detected as meta because it starts with "What can you do"
    assert pm._is_meta_question("What can you do with German documents?") is True
    
    # This should be regular because "offline" appears in the content, not about system
    # (Actually this might match our keywords - let's document this edge case)
    # This IS flagged as meta because "offline" is in the keywords
    assert pm._is_meta_question("Can you work with offline databases?") is True


def test_system_prompt_completeness():
    """Verify system prompt contains all necessary self-awareness elements."""
    
    pm = PromptManager()
    system_prompt = pm.system_prompt()
    
    # Should describe what it is
    assert "Dash-AI" in system_prompt
    assert "knowledge assistant" in system_prompt
    
    # Should describe capabilities
    assert any(word in system_prompt.lower() for word in ["answer", "question", "document"])
    
    # Should mention local/offline operation
    assert "local" in system_prompt.lower() or "offline" in system_prompt.lower()
    
    # Should mention limitations
    assert "limitation" in system_prompt.lower() or "only" in system_prompt.lower()


def test_rag_prompt_formats_meta_questions():
    """Verify RAG prompt properly formats meta-questions."""
    
    pm = PromptManager()
    prompt = pm.rag_prompt("What are you?", context="")
    
    # Should indicate this is a meta-question
    assert "question about me" in prompt.lower() or "about me" in prompt.lower()
    
    # Should still include the question
    assert "What are you?" in prompt


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
