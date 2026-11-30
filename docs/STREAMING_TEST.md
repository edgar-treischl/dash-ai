# Frontend Streaming Test Plan

## Summary of Changes

The backend streaming support (from commit f3e3556) was not wired to the frontend. This test verifies the fix:

1. **Backend** (Already working in f3e3556):
   - `/api/query/stream` endpoint returns Server-Sent Events (SSE)
   - `app.stream_question()` yields tokens from Ollama

2. **Frontend** (Fixed in this commit):
   - `askQuestionWithStreaming()` consumes SSE stream
   - Real-time `onChunk` callback displays tokens as they arrive
   - App.tsx now uses streaming with state updates

## Test Environment Setup

### Prerequisites
```bash
# 1. Ensure Ollama is running
ollama serve

# 2. In another terminal, verify mistral is available
ollama list
# Should show: mistral (or similar model from config)

# 3. Backend should be running
cd /Users/edgar/Development/dash/dash-ai
uv run dash-ai ingest data/knowledge/*.md  # Ingest sample docs if needed
```

### Start Backend API
```bash
cd /Users/edgar/Development/dash/dash-ai
uv run python -m src.dash_ai.api.main
# OR if using FastAPI dev server
# uv run python -m uvicorn src.dash_ai.api.routes:app --host localhost --port 8000
```

### Start Frontend Dev Server
```bash
cd /Users/edgar/Development/dash/dash-ai/frontend
npm run dev
# Should open http://localhost:5173
```

## Manual Test Cases

### Test 1: Verify SSE Endpoint Responds
```bash
curl -X POST http://localhost:8000/api/query/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "What is a document?"}' \
  -N  # No buffering to see streaming

# Expected output:
# data: {"chunk":"The"}
# data: {"chunk":" document"}
# data: {"chunk":" is"}
# ...
```

### Test 2: Frontend Streaming Display (Manual)
1. Open http://localhost:5173 in browser
2. Enter question: "What is RAG?"
3. Click "Send question"
4. **Expected behavior**:
   - Answer starts appearing immediately (token by token)
   - Text accumulates in real-time
   - No loading state once first token arrives
   - Response inspector shows complete `chunk` field

### Test 3: Error Handling
1. Ask a question with Ollama stopped
2. **Expected**: Error message appears in UI
3. Backend should send error in SSE stream

### Test 4: Multiple Questions
1. Ask a question, wait for complete response
2. Clear input, ask another question
3. Verify second answer streams correctly
4. Response inspector should show latest response

## Verification Checklist

- [ ] Frontend builds without errors: `npm run build`
- [ ] SSE endpoint returns chunks (curl test)
- [ ] Tokens appear one-by-one in browser (not all at once)
- [ ] "Generating response..." loading state visible briefly or not
- [ ] Response inspector shows accumulated chunk field
- [ ] Error messages display on network/backend failure
- [ ] Multiple questions work sequentially

## Technical Details

### Client-Side Streaming (SSE)
```typescript
// Real-time callback as chunks arrive
const data = await askQuestionWithStreaming(question, (chunk) => {
  setAnswer(prev => prev + chunk)  // Triggers re-render immediately
});
```

### Server-Sent Events Format
```
POST /api/query/stream
Response (streaming):
data: {"chunk":"token1"}
data: {"chunk":"token2"}
...
```

### Key Files Changed
- `frontend/src/api/client.ts`: Added `askQuestionWithStreaming()` and updated `askQuestion()`
- `frontend/src/App.tsx`: Changed to use streaming with chunk callback

## Troubleshooting

### No tokens appearing
1. Verify Ollama is running: `curl http://localhost:11434`
2. Check backend is accessible: `curl http://localhost:8000/health` (or similar)
3. Check browser console for JS errors
4. Verify CORS is not blocking requests (check browser DevTools Network tab)

### All tokens appear at once
- Backend is buffering; ensure `/api/query/stream` is being used
- Check response headers: should include `Content-Type: text/event-stream`

### UI not updating
- Check React DevTools to see if `answer` state is updating
- Look for console errors about React hooks
