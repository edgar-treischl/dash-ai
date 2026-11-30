# Self-Aware RAG: Implementation Guide

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                   User Question                          │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼
        ┌──────────────────────────┐
        │  PromptManager           │
        │  .answer(question)       │
        └──────┬───────────────────┘
               │
               ├─→ _is_meta_question()? ◀─── NEW
               │
        ┌──────▼───────────────────┐
        │  Retriever               │
        │  .retrieve(question)     │
        └──────┬───────────────────┘
               │
        ┌──────▼───────────────────────────────────────┐
        │          Documents Found?                     │
        └──────┬────────────────────┬──────────────────┘
               │ YES                │ NO
               │                    │
        ┌──────▼─────────────┐  ┌──▼──────────────────┐
        │  Regular Answer    │  │ Is meta-question?  │ ◀─── NEW
        │  (use context)     │  └──┬─────────────┬────┘
        └──────┬─────────────┘     │ YES         │ NO
               │                   │             │
               │            ┌──────▼─────┐      │
               │            │ Use System  │      │
               │            │ Context     │      │
               │            └──────┬──────┘      │
               │                   │        ┌────▼──────┐
               │                   │        │ "Couldn't │
               │                   │        │  find     │
               │                   │        │  info"    │
               │                   │        └────┬──────┘
               │                   │             │
               └───────┬───────────┴─────────────┘
                       │
                       ▼
        ┌──────────────────────────┐
        │  Model.generate()        │
        │  (with system prompt)    │
        └──────┬───────────────────┘
               │
               ▼
        ┌──────────────────────────┐
        │  Generated Answer        │
        └──────────────────────────┘
```

## Component Details

### 1. SYSTEM_CONTEXT (Core Self-Knowledge)

**Location:** `src/dash_ai/core/prompts.py:5-22`

```python
SYSTEM_CONTEXT = """You are Dash-AI, a local-first knowledge assistant...
**What you are:**
- A retrieval-augmented generation (RAG) system
- Powered by local language models (Ollama)
...
**What you can do:**
- Answer questions using ingested documents
- Provide source references
- Support multilingual queries
...
**Your limitations:**
- Document-based only
- No internet access
- Local operation only
"""
```

**Purpose:** Provides foundational self-knowledge embedded in the system prompt

---

### 2. Meta-Question Detection

**Location:** `src/dash_ai/core/prompts.py:67-100`

```python
def _is_meta_question(self, question: str) -> bool:
    meta_keywords = {
        "who are you",
        "what are you",
        "what can you do",
        "what is dash-ai",
        ... (19 keywords total)
    }
    question_lower = question.lower().strip()
    return any(keyword in question_lower for keyword in meta_keywords)
```

**Purpose:** Quickly identify questions about the system itself

**Keywords covered:**
- Identity: "who are you", "what are you"
- Capabilities: "what can you do", "what can i use you for"
- Technical: "what is a rag", "how does this work"
- Infrastructure: "cloud", "local", "offline", "do you need internet"

---

### 3. Smart RAG Prompt

**Location:** `src/dash_ai/core/prompts.py:43-65`

```python
def rag_prompt(self, question, context, history):
    if self._is_meta_question(question):
        parts.append(
            "This is a question about me (Dash-AI) or my capabilities. "
            "Use the system context provided to answer this directly."
        )
    # ... rest of prompt construction
```

**Purpose:** Signals to the model when it's handling a meta-question

---

### 4. Fallback Answering

**Location:** `src/dash_ai/answering/engine.py:36-56`

**Non-Meta Path (Existing behavior):**
```python
if not results:
    return "I couldn't find any relevant information..."
```

**Meta-Question Path (NEW):**
```python
if not results:
    if self.prompt_manager._is_meta_question(question):
        prompt = self.prompt_manager.rag_prompt(question, context="")
        response = self.model.generate(prompt, system_prompt=...)
        return response, []
```

**Purpose:** Provide answers for self-aware questions without documents

---

## Data Flow Examples

### Example 1: Meta-Question
```
Input: "What are you?"

1. PromptManager._is_meta_question() → True (matches "what are you")
2. Retriever.retrieve() → [] (no documents match)
3. Check: is meta? → YES
4. Generate using system context
5. Output: "I am Dash-AI, a local RAG system..."
```

### Example 2: Regular Question (No Match)
```
Input: "What is obscure concept?"

1. PromptManager._is_meta_question() → False
2. Retriever.retrieve() → [] (no documents match)
3. Check: is meta? → NO
4. Output: "I couldn't find any relevant information..."
```

### Example 3: Regular Question (Match)
```
Input: "What is Python?"

1. PromptManager._is_meta_question() → False
2. Retriever.retrieve() → [doc1, doc2] (match found!)
3. Build context from documents
4. Generate answer using context
5. Output: "Python is a programming language..."
   Sources: [doc1, doc2]
```

---

## Testing Strategy

### Unit Tests (test_prompts.py)
- System prompt completeness
- Meta-question detection accuracy
- Prompt formatting
- Language support

### Integration Tests (test_self_aware_integration.py)
- End-to-end meta-question answering
- Streaming meta-questions
- Regular questions still work
- Comprehensive keyword coverage
- Edge cases

### Running Tests
```bash
# All self-aware RAG tests
uv run pytest tests/test_prompts.py tests/test_self_aware_integration.py -v

# With coverage
uv run pytest tests/test_prompts.py tests/test_self_aware_integration.py --cov=src/dash_ai
```

---

## Customization Points

### Add More Keywords
```python
# In PromptManager._is_meta_question()
meta_keywords.add("your pricing")  # New keyword
meta_keywords.add("future plans")  # New keyword
```

### Enhance System Context
```python
# In PromptManager.SYSTEM_CONTEXT
SYSTEM_CONTEXT = """
You are Dash-AI...
**Additional capabilities:**
- Vector search support
- Document summarization
- ...
"""
```

### Language-Specific Awareness
```python
# Make SYSTEM_CONTEXT language-aware
def _get_context_for_language(self, language: str):
    contexts = {
        "English": "You are Dash-AI...",
        "German": "Du bist Dash-AI...",
    }
```

---

## Performance Characteristics

| Aspect | Impact |
|--------|--------|
| String comparisons | O(1) lookup with set, O(n) for question keywords |
| Memory overhead | ~1KB for SYSTEM_CONTEXT constant |
| Latency per query | <1ms for meta-question detection |
| Model calls | No additional calls (same as before) |
| Backward compatibility | 100% - existing behavior preserved |

---

## Debugging

### Check if question is detected as meta:
```python
from dash_ai.core.prompts import PromptManager

pm = PromptManager()
print(pm._is_meta_question("What can you do?"))  # True
print(pm._is_meta_question("What is Python?"))   # False
```

### View system prompt:
```python
pm = PromptManager()
print(pm.system_prompt())
```

### View RAG prompt for meta-question:
```python
prompt = pm.rag_prompt("What are you?", context="")
print(prompt)  # Shows meta-question signal
```

---

## Future Enhancements

### 1. Dynamic Capability Discovery
```python
def _get_capabilities_from_config(self) -> str:
    config = Config()
    formats = config.get("ingestion", "supported_formats")
    return f"I support: {', '.join(formats)}"
```

### 2. System Status Integration
```python
# Include in system context
f"Model: {self.model_name}"
f"Storage: {self.storage_backend}"
f"Documents ingested: {count}"
```

### 3. Contextual Help
```python
def _suggest_help(self, question: str) -> str:
    if "how do i" in question.lower():
        return "Here's how to get started: ..."
```

### 4. Version Information
```python
# Add version to responses
SYSTEM_CONTEXT = """
You are Dash-AI v1.0...
"""
```

---

## Related Documentation

- **SELF_AWARE_RAG.md** — Complete technical documentation
- **src/dash_ai/core/prompts.py** — Core implementation
- **src/dash_ai/answering/engine.py** — Integration with answering engine
- **tests/test_prompts.py** — Unit tests
- **tests/test_self_aware_integration.py** — Integration tests
