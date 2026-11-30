"""Language detection utilities for RAG system."""

import re
from typing import Literal


def detect_language(text: str) -> Literal["English", "German", "Unknown"]:
    """Detect if text is primarily English or German.
    
    Uses heuristic patterns for common German characters and words.
    Returns Unknown if ambiguous.
    
    Args:
        text: Text to analyze (typically a user question)
        
    Returns:
        Detected language, or "Unknown" when evidence is missing or tied.
    """
    if not text or len(text.strip()) < 2:
        return "Unknown"
    
    text_lower = text.lower()
    
    # German-specific patterns
    german_patterns = [
        # German special characters
        r'[äöüßÄÖÜ]',
        # Common German question words
        r'\b(wer|was|wann|wo|wie|welch(?:e|er|es|en|em)?|warum|woher|wohin|bin|bist|ist|sind|seid|sein|habe|hat|habt|haben|werde|wirst|wird|werden|werdet)\b',
        # Common German articles and pronouns
        r'\b(der|die|das|den|dem|des|ein|eine|einem|einen|einer|eines|ich|du|er|sie|es|wir|ihr|sie)\b',
        # Common German verbs and words
        r'\b(kannst|könnt|könnte|müsste|sollte|dürfte|machen|tun|gehen|kommen|sagen|denken|wissen|verstehen|arbeiten|leben|bleiben|brauchen|fallen|führen|lassen|führen|finden|folgen|fragen|führen|geben|gefallen|gelten|genießen|gewinnen|glauben|greifen|grüßen|gucken|gummi|gürtel|guter|habe|halt|hasen|haß|haupt|häufig|haupt)\b',
        # German question indicators
        r'\b(du|sie|ich|wir|ihr|es)\s+(bist|sind|bin|seid|bisen)',
        # Common German words
        r'\b(danke|bitte|ja|nein|nee|hallo|hallo)\b',
        r'\b(weg|zeit|teil|art|art|form|wort|schrift|sprache|land|staat|stadt|dorf|kirche|haus|baum|blume|frucht|tier|fisch|vogel|mensch|mann|frau|kind|name|farbe|zahl|licht|schatten|hitze|kälte|wärme|wasser|feuer|stein|sand|gras|blatt|berg|fluss|see|meer|insel|wald|baum|blume|straße|brücke|schiff|boot|auto|zug|flugzeug|traum|hoffnung|angst|liebe|haß|freude|trauer|schmerz|freundschaft|treue|tapferkeit|weisheit|gerechtigkeit|pflicht|ehre|schande|ruhm|ruf|ruf|name|titel|rang|stand|klasse|art|gattung|sorte|type|kind|sorte|typ)\b',
    ]
    
    # English-specific patterns
    english_patterns = [
        # Common English question words
        r'\b(who|what|when|where|why|how|which|is|are|am|be|being|been|have|has|had|do|does|did|will|would|should|could|can|may|might|must|ought)\b',
        # English articles and pronouns
        r'\b(the|a|an|i|you|he|she|it|we|they|me|him|her|us|them)\b',
        # Common English words
        r'\b(hello|hi|thanks|please|yes|no|okay|ok|sure|right|good|bad|nice|great|really|very|much|more|most|some|any|all|many|few|several|another|other|same|different|new|old|first|last|next|only|own|even|even|then|now|here|there|today|tomorrow|yesterday|always|sometimes|never|just|still|also|again|maybe|perhaps|probably|certainly|certainly)\b',
    ]
    
    # Count German pattern matches
    german_score = sum(1 for pattern in german_patterns if re.search(pattern, text_lower))
    
    # Count English pattern matches
    english_score = sum(1 for pattern in english_patterns if re.search(pattern, text_lower))
    
    # German characters have high weight
    if re.search(r'[äöüßÄÖÜ]', text):
        german_score += 2
    
    # Decide based on scores
    if german_score > english_score:
        return "German"
    if english_score > german_score:
        return "English"
    return "Unknown"


def get_language_instruction(language: str) -> str:
    """Get language-specific instruction for model prompts.
    
    Args:
        language: Language name ("English" or "German")
        
    Returns:
        Language-specific instruction for the model
    """
    if language == "German":
        return (
            "Antworte auf Deutsch und nur auf Deutsch. "
            "Füge keine englische Übersetzung oder zweisprachige Wiederholung hinzu, "
            "es sei denn, die aktuelle Frage verlangt dies ausdrücklich. "
            "Die Sprache der Dokumente und früherer Antworten bestimmt nicht die Antwortsprache. "
            "Behalte Eigennamen, Code und Quellenangaben unverändert bei."
        )
    else:
        return (
            "Answer in English and only in English. "
            "Do not add a translation or a bilingual repetition unless the current question "
            "explicitly requests it. The language of documents and previous answers does not "
            "determine the response language. Preserve proper names, code and source references."
        )
