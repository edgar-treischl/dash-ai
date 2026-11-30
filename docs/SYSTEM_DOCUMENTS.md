# System Documents: Self-Aware RAG via Ingested Content

## Overview

Dash-AI now supports **system documents**—special ingested documents that define what Dash-AI is and what it can do. This provides a more flexible alternative (or complement) to hardcoded system prompts.

## Why System Documents?

**Advantages:**
- ✓ Update knowledge without code changes
- ✓ Version control via git
- ✓ Share documentation with users and developers
- ✓ Meta-questions retrieve from actual knowledge, not hardcoded text
- ✓ Single source of truth for system capabilities

## How It Works

```
Meta-Question Asked
         ↓
Retrieve relevant documents
         ↓
System documents (About Dash-AI) found?
         ├─ YES → Prioritize them in context
         └─ NO → Use fallback system prompt
         ↓
Generate answer using prioritized docs
```

## System Documents

### Primary System Document

**File:** `data/knowledge/ABOUT_DASHAIN.md`

This is the main system document containing:
- **What is Dash-AI** — Identity and purpose
- **What Can Dash-AI Do** — Core capabilities with sub-sections
- **Limitations** — What Dash-AI cannot do
- **How Does It Work** — Architecture overview
- **Configuration & Troubleshooting** — Practical info
- **Extensibility** — How to add features

## Updating System Knowledge

### Edit the Document

```bash
nano data/knowledge/ABOUT_DASHAIN.md
```

Update sections like capabilities or limitations. Keep language clear and user-focused.

### Re-ingest

```bash
dash-ai ingest data/knowledge/ABOUT_DASHAIN.md
```

The changes are immediately available to the RAG.

### Test

```bash
dash-ai ask "What can you do?"
```

## Prioritization Logic

When a **meta-question** is detected:

1. **Search for documents** using normal retrieval
2. **Check source names** for system docs (matches: `about*`, `*dashain*`)
3. **Prioritize system docs** in the retrieved results
4. **Build context** with system docs first
5. **Generate answer** using prioritized context

### Example

```
Q: "What languages do you support?"

Retrieval results:
  1. ABOUT_DASHAIN.md   (score: 0.92)  ← System doc
  2. language_guide.md  (score: 0.85)
  
After prioritization:
  1. ABOUT_DASHAIN.md   ← Moved to first
  2. language_guide.md

Answer uses ABOUT_DASHAIN.md first
```

## Multiple System Documents

Create additional system docs by name:

```
data/knowledge/
├── ABOUT_DASHAIN.md           (Primary)
├── FEATURES.md                (Detailed features)
├── TROUBLESHOOTING.md         (Common issues)
└── API_REFERENCE.md           (Python API)
```

Names with "about" or "dashain" are recognized as system docs.

## Fallback Behavior

If no documents match a meta-question:

```
Q: "What are you?"
Retrieval: Empty
Is meta-question? YES
         ↓
Use hardcoded system prompt (fallback)
         ↓
Answer: "I am Dash-AI, a local RAG system..."
```

This ensures meta-questions always get answered.

## Testing

```bash
uv run pytest tests/test_system_docs.py -v
```

Verifies:
- System docs are prioritized for meta-questions
- System doc names are recognized
- Fallback works when docs aren't found
- Regular questions don't prioritize system docs

## Workflow: Adding New Capabilities

### 1. Update Document

Edit `data/knowledge/ABOUT_DASHAIN.md` and add new feature to relevant section.

### 2. Re-ingest

```bash
dash-ai ingest data/knowledge/ABOUT_DASHAIN.md
```

### 3. Test

```bash
dash-ai ask "What features do you have?"
```

**No code changes needed!**

## Best Practices

### ✓ Do:
- Keep system docs **up-to-date** with actual features
- Use **clear section headings** that match common questions
- Document **limitations** honestly
- Keep language **accessible** to new users
- Test after updates

### ✗ Don't:
- Hardcode version numbers
- Duplicate info between system docs and code
- Make docs overly technical for FAQ sections
- Leave outdated capabilities

## Implementation Details

### Prioritization Method

**Location:** `src/dash_ai/answering/engine.py`

```python
def _prioritize_system_docs(self, results):
    """Prioritize system documents for meta-questions."""
    system_docs = []
    other_docs = []
    
    for doc, score in results:
        if "about" in doc.source.lower() or "dashain" in doc.source.lower():
            system_docs.append((doc, score))
        else:
            other_docs.append((doc, score))
    
    return system_docs + other_docs
```

### Integration Points

```python
# In answer() and answer_stream() methods
if is_meta and results:
    results = self._prioritize_system_docs(results)
```

## Example Scenario

**Before:** System doc says "Markdown only"
```markdown
### Supported Input Formats
- Markdown (.md files)
```

**You add PDF support in code**

**Update document:**
```markdown
### Supported Input Formats
- Markdown (.md files)
- PDF (.pdf files)
```

**Re-ingest:**
```bash
dash-ai ingest data/knowledge/ABOUT_DASHAIN.md
```

**Test:**
```bash
dash-ai ask "What file formats do you support?"
```

Output now includes PDF without any code changes!

## Troubleshooting

### System doc not prioritized?
- Check filename contains "about" or "dashain"
- Verify document was ingested
- Ensure retriever returns it

### Question not matching doc?
- Check document contains those keywords
- Try simpler search terms
- Verify full-text search indexing

### Fallback used instead of doc?
- Retriever didn't find the document
- Fallback system prompt is activated
- Both provide answers, system doc just more comprehensive

---

**Files:**
- `data/knowledge/ABOUT_DASHAIN.md` — Main system document
- `src/dash_ai/answering/engine.py` — Prioritization logic
- `tests/test_system_docs.py` — Tests

**Related:**
- `SELF_AWARE_RAG.md` — Hardcoded system prompt approach
- `IMPLEMENTATION_GUIDE.md` — Overall architecture
