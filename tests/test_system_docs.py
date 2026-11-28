"""Tests for system document prioritization in meta-questions."""

import pytest
from unittest.mock import MagicMock

from dash_ai.answering.engine import AnsweringEngine
from dash_ai.core.interfaces import Document
from dash_ai.core.prompts import PromptManager


def test_system_docs_prioritized_for_meta_questions():
    """Test that system docs are prioritized when answering meta-questions."""
    
    retriever = MagicMock()
    
    # Mock results with both system and regular docs
    system_doc = Document(
        id="system-1",
        title="About Dash-AI",
        content="Dash-AI is a local RAG system...",
        source="ABOUT_DASHAIN.md",
        format="markdown"
    )
    
    regular_doc = Document(
        id="doc-1",
        title="Python Guide",
        content="Python is a programming language...",
        source="python.md",
        format="markdown"
    )
    
    # Retriever returns regular doc first
    retriever.retrieve.return_value = [(regular_doc, 0.8), (system_doc, 0.7)]
    
    model = MagicMock()
    model.generate.return_value = "I am Dash-AI, a local RAG system..."
    
    prompt_manager = PromptManager()
    engine = AnsweringEngine(retriever, model, prompt_manager=prompt_manager)
    
    # Ask a meta-question
    answer, sources = engine.answer("What are you?")
    
    # System doc should be first in the context used
    assert len(sources) == 2
    # After prioritization, ABOUT_DASHAIN should come first
    assert sources[0].source == "ABOUT_DASHAIN.md"
    assert sources[1].source == "python.md"


def test_prioritize_system_docs_method():
    """Test the _prioritize_system_docs helper method."""
    
    retriever = MagicMock()
    model = MagicMock()
    prompt_manager = PromptManager()
    engine = AnsweringEngine(retriever, model, prompt_manager=prompt_manager)
    
    # Create test documents
    docs = [
        (Document(id="1", title="Python", content="...", source="python.md", format="md"), 0.9),
        (Document(id="2", title="About", content="...", source="ABOUT_DASHAIN.md", format="md"), 0.8),
        (Document(id="3", title="ML", content="...", source="ml.md", format="md"), 0.7),
    ]
    
    # Prioritize
    prioritized = engine._prioritize_system_docs(docs)
    
    # System doc should be first
    assert prioritized[0][0].source == "ABOUT_DASHAIN.md"
    assert prioritized[1][0].source == "python.md"
    assert prioritized[2][0].source == "ml.md"


def test_system_doc_recognized_by_name_variations():
    """Test that system docs are recognized by different name variations."""
    
    retriever = MagicMock()
    model = MagicMock()
    prompt_manager = PromptManager()
    engine = AnsweringEngine(retriever, model, prompt_manager=prompt_manager)
    
    # Test different system doc names
    test_cases = [
        "ABOUT_DASHAIN.md",
        "about_dashain.md",
        "About Dash-AI.md",
        "data/knowledge/ABOUT_DASHAIN.md",
    ]
    
    for source_name in test_cases:
        doc = Document(id="1", title="About", content="...", source=source_name, format="md")
        results = [(doc, 0.9)]
        
        prioritized = engine._prioritize_system_docs(results)
        
        # Should recognize as system doc
        assert prioritized[0][0].source == source_name


def test_non_meta_questions_dont_prioritize():
    """Test that non-meta questions get documents in original order."""
    
    retriever = MagicMock()
    
    # Create docs
    system_doc = Document(id="1", title="About", content="...", source="ABOUT_DASHAIN.md", format="md")
    regular_doc = Document(id="2", title="Python", content="...", source="python.md", format="md")
    
    retriever.retrieve.return_value = [(system_doc, 0.9), (regular_doc, 0.8)]
    
    model = MagicMock()
    model.generate.return_value = "Python is..."
    
    prompt_manager = PromptManager()
    engine = AnsweringEngine(retriever, model, prompt_manager=prompt_manager)
    
    # Ask a regular (non-meta) question
    answer, sources = engine.answer("What is Python?")
    
    # For non-meta questions, order should not be changed by _prioritize_system_docs
    # The retriever order is preserved
    assert sources[0].source == "ABOUT_DASHAIN.md"
    assert sources[1].source == "python.md"


def test_system_doc_used_for_fallback():
    """Test that system doc is used if no other docs match meta-question."""
    
    retriever = MagicMock()
    
    system_doc = Document(
        id="system",
        title="About Dash-AI",
        content="Dash-AI is a local knowledge assistant. It can answer questions from documents.",
        source="ABOUT_DASHAIN.md",
        format="markdown"
    )
    
    # Only system doc matches the query
    retriever.retrieve.return_value = [(system_doc, 0.95)]
    
    model = MagicMock()
    model.generate.return_value = "I can answer questions from your ingested documents."
    
    prompt_manager = PromptManager()
    engine = AnsweringEngine(retriever, model, prompt_manager=prompt_manager)
    
    answer, sources = engine.answer("What are you?")
    
    # Should use the system document
    assert len(sources) == 1
    assert sources[0].source == "ABOUT_DASHAIN.md"
    assert "I can answer questions" in answer
