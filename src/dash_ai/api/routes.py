
import json
import subprocess

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from .schemas import QueryRequest
from dash_ai.app import App

router = APIRouter(prefix="/api", tags=["query"])

CLI_TIMEOUT = 300


@router.post("/query/stream")
def query_stream(request: QueryRequest):
    """Stream RAG answer chunks using server-sent events."""
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question cannot be empty")

    try:
        app = App()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    def events():
        try:
            for chunk in app.stream_question(question):
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'error': str(exc)})}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/query")
def query(request: QueryRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty",
        )

    try:
        result = subprocess.run(
            [
                "uv",
                "run",
                "dash-ai",
                "ask",
                "--json",
                question,
            ],
            capture_output=True,
            text=True,
            timeout=CLI_TIMEOUT,
            check=False,
        )

    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail="LLM request timed out",
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="Could not find the uv executable",
        )

    if result.returncode != 0:
        error_detail = result.stderr[-500:] if result.stderr else "Unknown error"
        raise HTTPException(
            status_code=502,
            detail={
                "message": "RAG pipeline execution failed",
                "error": error_detail,
            },
        )

    try:
        response = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=502,
            detail="CLI did not return valid JSON",
        )

    return response

