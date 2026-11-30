# German RAG Usage Guide

## Overview
The dash-ai RAG system now fully supports German language queries alongside English.

## Working Examples

### German Queries ✅
```
"Was ist Dash?"
"Welche Apps gibt es?"
"Schüler Daten"
"Fortbildungsapp"
"Plattform für Daten"
"Was kann ich mit Dash machen?"
```

### English Queries ✅
```
"What is Dash?"
"Tell me about the platform"
"data analytics"
"educational management"
"Which apps are available?"
```

### Mixed Language Queries ✅
```
"Dash platform Daten"
"apps and analytics Schüler"
```

## How It Works

### Query Processing
1. **Tokenization**: Unicode-aware word splitting (not English-specific)
2. **Stop Word Removal**: Filters common words
   - English: "the", "a", "is", "and", "about", etc.
   - German: "der", "die", "ist", "und", "ein", etc.
3. **Prefix Matching**: Enables partial word matching
   - "Fortbild*" matches "Fortbildungsapp"
   - "Steuer*" matches "Steuerungstool"
4. **OR Operator**: Any matched word returns results

## Technical Details

### Tokenizer
- **Type**: unicode61 (FTS5 multilingual tokenizer)
- **Supports**: English, German, and other Unicode languages
- **Handles**: Umlauts (ä, ö, ü, ß) and special characters

### Stop Words
Complete lists available in `src/dash_ai/knowledge/storage.py`

### Database
- Uses SQLite with FTS5 (Full-Text Search 5) virtual tables
- Automatically recreates with new tokenizer on first run
- Database path: `data/knowledge.db`

## Troubleshooting

### "No results found" for German queries

**Cause**: Stop words only (e.g., "Was ist das?")
- Remove stop words: "das" is filtered
- Try: "Dash" instead of "Was ist Dash?"

**Cause**: Very specific compound words not in documents
- Try partial words: "Daten" instead of exact phrase
- Use prefix matching: "Schüler" for "Schülerverwaltung"

### Case Sensitivity
Queries are case-insensitive:
- "DASH" = "dash" = "Dash" ✅

### Punctuation
Punctuation is ignored:
- "Was ist Dash?" = "Was ist Dash" ✅
- "Schüler-Daten" = "Schüler Daten" ✅

## Document Language

Documents can be in any language (or mixed):
- English documents with German titles
- German documents with English sections
- Mixed language content

The system finds relevant content regardless of language mix.

## Performance

- Typical query: < 50ms
- Indexing all documents: auto on first run
- Database size: ~70KB for sample corpus

## Configuration

No special configuration needed. The system automatically:
1. Detects language from query content
2. Applies appropriate tokenization
3. Filters relevant stop words
4. Returns results in order of relevance

## Future Enhancements

Potential improvements:
- Automatic language detection UI feedback
- Lemmatization for German verb forms
- Accent-insensitive matching
- Custom stop word configuration
