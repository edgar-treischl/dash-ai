#!/bin/bash

set -e

echo "=== Dash AI Streaming Test ==="
echo ""

# Check if Ollama is running
echo "1. Checking if Ollama is running..."
if ! curl -s http://localhost:11434 > /dev/null 2>&1; then
    echo "   ❌ Ollama not running. Start it with: ollama serve"
    exit 1
fi
echo "   ✅ Ollama is running"

# Check if FastAPI backend is running
echo ""
echo "2. Checking if FastAPI backend is running..."
if ! curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "   ❌ Backend not running at http://localhost:8000"
    echo "   Start it with: uv run python -m src.dash_ai.api.main"
    exit 1
fi
echo "   ✅ Backend is running"

# Test SSE endpoint
echo ""
echo "3. Testing /api/query/stream endpoint (first 5 tokens)..."
echo ""

# Run curl and timeout after 2 seconds to get a sample
timeout 2 curl -s -X POST http://localhost:8000/api/query/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "What is a document?"}' \
  -N | head -20 || true

echo ""
echo ""
echo "4. Testing in browser..."
echo "   Open: http://localhost:5173"
echo "   Ask a question and verify tokens appear one by one"
echo ""
echo "✅ Streaming test setup complete!"
