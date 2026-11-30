# Self-Aware RAG Implementation

## Problem Statement

Previously, when asking the RAG "What are you?" or "What can you do?", it would respond with "I couldn't find any relevant information" because:
1. These meta-questions don't match ingested documents
2. The system had no built-in knowledge about itself
3. The generic system prompt didn't describe capabilities or limitations

## Solution: Three-Part Approach

### 1. **Enhanced System Prompt** (Core Self-Awareness)
The `PromptManager.system_prompt()` now includes explicit self-knowledge:
- **Identity**: "You are Dash-AI, a local-first knowledge assistant"
- **Capabilities**: RAG, multilingual support, source citations, offline operation
- **Limitations**: Document-based only, no internet access, local-only

### 2. **Meta-Question Detection** (Smart Routing)
Added `_is_meta_question()` method that detects questions about:
- System identity: "What are you?", "Who are you?"
- Capabilities: "What can you do?", "What languages do you support?"
- Technical details: "What is a RAG?", "How do you work?"
- Offline/online: "Do you need internet?", "Are you cloud-based?"
- Limitations: "What are your limitations?"

### 3. **Fallback Answering for Meta-Questions** (Graceful Handling)
When no documents are retrieved:
- Regular questions → Return "couldn't find information"
- Meta-questions → Use system context to generate an answer directly

## How It Works

### Example Flow: "What are you?"

```
User Question: "What are you?"
         ↓
  Retrieval (no documents match)
         ↓
  Is it a meta-question? YES
         ↓
  Use system context from SYSTEM_CONTEXT constant
         ↓
  Generate answer using system prompt
         ↓
  "I am Dash-AI, a local-first knowledge assistant that..."
```

### Code Architecture

```python
# In src/dash_ai/core/prompts.py

class PromptManager:
    # Self-knowledge embedded in constant
    SYSTEM_CONTEXT = """
    You are Dash-AI, a local-first knowledge assistant...
    - Capabilities: RAG, offline, source citations
    - Limitations: Document-based, no internet
    """
    
    def system_prompt(self) -> str:
        # Returns SYSTEM_CONTEXT + behavior guidelines
        
    def _is_meta_question(self, question: str) -> bool:
        # Detects meta-keywords
        
    def rag_prompt(self, question, context) -> str:
        # Flags meta-questions for the model
```

```python
# In src/dash_ai/answering/engine.py

class AnsweringEngine:
    def answer(self, question: str) -> Tuple[str, List[Document]]:
        results = self.retriever.retrieve(question)
        
        if not results:
            # NEW: Check if it's a meta-question
            if self.prompt_manager._is_meta_question(question):
                # Answer using system context
                prompt = self.prompt_manager.rag_prompt(question, context="")
                response = self.model.generate(prompt, system_prompt=...)
                return response, []
            
            # Otherwise, standard "no information" response
            return "I couldn't find any relevant information..."
```

## Testing

### Unit Tests (tests/test_prompts.py)
- ✓ System prompt contains self-awareness keywords
- ✓ Meta-question detection works for various phrasings
- ✓ Regular questions are not flagged as meta
- ✓ RAG prompt properly handles both meta and regular questions
- ✓ Empty context is handled gracefully
- ✓ Language-specific prompts work correctly

**Run tests:**
```bash
uv run pytest tests/test_prompts.py -v
```

### Integration Testing
Example meta-questions now work:
```
Q: "What are you?"
A: "I am Dash-AI, a local-first knowledge assistant. I use retrieval-augmented 
    generation (RAG) to answer questions based on documents you provide..."

Q: "What can you do?"
A: "I can answer questions from your ingested knowledge base, provide source 
    references, support multiple languages, and work entirely offline..."

Q: "Do you need internet?"
A: "No, I operate completely locally on your machine using Ollama..."
```

## Customization

### Adding More Self-Knowledge
Edit `SYSTEM_CONTEXT` in `src/dash_ai/core/prompts.py`:

```python
SYSTEM_CONTEXT = """
You are Dash-AI...
**Additional capabilities you can add:**
- Vector search support
- Document summarization
- Fact checking
...
"""
```

### Customizing Meta-Question Keywords
Extend `_is_meta_question()` in `PromptManager`:

```python
def _is_meta_question(self, question: str) -> bool:
    meta_keywords = {
        # ... existing keywords ...
        "pricing",        # New
        "features",       # New
        "configuration",  # New
    }
    return any(keyword in question.lower() for keyword in meta_keywords)
```

### Language-Specific Self-Knowledge
Could extend `SYSTEM_CONTEXT` to be language-aware:

```python
def __init__(self, language: str = "English"):
    self.language = language
    self.context = self._get_context_for_language(language)

def _get_context_for_language(self, language: str) -> str:
    contexts = {
        "English": "You are Dash-AI, a local-first...",
        "German": "Du bist Dash-AI, ein lokal betriebener...",
    }
    return contexts.get(language, contexts["English"])
```

## Benefits

| Aspect | Before | After |
|--------|--------|-------|
| "What are you?" | ❌ No answer | ✅ Self-describes purpose |
| "What can you do?" | ❌ No answer | ✅ Lists capabilities |
| "Do you need internet?" | ❌ No answer | ✅ Explains offline operation |
| Regular questions | ✅ Works | ✅ Still works |
| System knowledge | ❌ No built-in | ✅ Embedded in system prompt |
| Future extensibility | ⚠️ Limited | ✅ Easy to extend |

## Edge Cases Handled

1. **Empty document retrieval** → Check if meta-question before defaulting
2. **Multilingual queries** → System context uses language param
3. **Conversation history** → History preserved even for meta-questions
4. **Mixed queries** → "What can you do with German documents?" handled correctly

## Performance Impact

- ✓ Negligible: One additional string comparison per query
- ✓ No external calls or model overhead
- ✓ Scales linearly with query volume

## Future Enhancements

1. **Dynamic self-knowledge**: Load capabilities from actual components
   ```python
   def _get_capabilities_from_config(self) -> str:
       # Read from config/settings.yaml
       return f"Supported formats: {SUPPORTED_FORMATS}"
   ```

2. **Contextual help**: Route "how do I..." to usage documentation
3. **System status**: Include model name, storage backend, etc.
4. **Multi-turn meta-questions**: "What can you do with PDFs?" → Check config

## Related Files

- **src/dash_ai/core/prompts.py** — `PromptManager` with system context
- **src/dash_ai/answering/engine.py** — Meta-question routing in `answer()` method
- **tests/test_prompts.py** — Comprehensive test coverage
- **config/settings.yaml** — Can be extended with self-awareness config
