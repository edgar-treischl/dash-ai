"""Tests for language detection functionality."""

import pytest

from dash_ai.core.language_detection import detect_language, get_language_instruction


class TestDetectLanguage:
    """Test language detection."""

    def test_detect_german_question(self):
        """Test detection of German questions."""
        # German question words
        assert detect_language("Wer hat dich gebaut?") == "German"
        assert detect_language("Was bist du?") == "German"
        assert detect_language("Wie funktioniert das?") == "German"
        assert detect_language("Kannst du mir helfen?") == "German"
        assert detect_language("Welche Daten werden verwendet?") == "German"
        assert detect_language("Ist Python installiert?") == "German"
        
    def test_detect_german_with_umlauts(self):
        """Test detection of German with special characters."""
        assert detect_language("Äpfel, Öl, Übergabe, Größe") == "German"
        assert detect_language("Schöne Grüße") == "German"
        
    def test_detect_english_question(self):
        """Test detection of English questions."""
        assert detect_language("Who built you?") == "English"
        assert detect_language("What are you?") == "English"
        assert detect_language("How does this work?") == "English"
        assert detect_language("Can you help me?") == "English"
        
    def test_detect_mixed_language(self):
        """Test detection with mixed languages."""
        # Mostly English with one German word (can go either way)
        result = detect_language("What is ein Baum?")
        assert result in ("English", "German", "Unknown")
        
        # Mostly German with one English word (can go either way)
        result = detect_language("Wer bist du und what are you?")
        # Should detect based on dominant language
        assert result in ("English", "German", "Unknown")
        
    def test_empty_or_very_short_input(self):
        """Test with empty or very short input."""
        assert detect_language("") == "Unknown"
        assert detect_language(" ") == "Unknown"
        assert detect_language("a") == "Unknown"
        assert detect_language("Python?") == "Unknown"
        
    def test_detect_german_common_words(self):
        """Test detection with common German words."""
        assert detect_language("Danke schön") == "German"
        assert detect_language("das Haus") == "German"
        assert detect_language("die Zeit") == "German"
        
    def test_detect_english_common_words(self):
        """Test detection with common English words."""
        assert detect_language("thank you") == "English"
        assert detect_language("the house") == "English"
        assert detect_language("hello world") == "English"


class TestGetLanguageInstruction:
    """Test language instruction generation."""

    def test_german_instruction(self):
        """Test German language instruction."""
        instruction = get_language_instruction("German")
        assert "Deutsch" in instruction
        assert "nur auf Deutsch" in instruction
        assert "keine englische Übersetzung" in instruction
        assert "ausdrücklich" in instruction
        
    def test_english_instruction(self):
        """Test English language instruction."""
        instruction = get_language_instruction("English")
        assert "English" in instruction
        
    def test_unknown_language_defaults_to_english(self):
        """Test that unknown language defaults to English."""
        instruction = get_language_instruction("French")
        assert "English" in instruction


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
