
import { useState } from "react";
import { Lightbulb, BookOpen, Search } from "lucide-react";
import { askQuestionWithStreaming, type QueryResponse, APIError } from "./api/client";
import "./App.css";

function App() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [rawResponse, setRawResponse] =
    useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();

    if (!question.trim() || loading) return;

    setLoading(true);
    setError("");
    setAnswer("");
    setRawResponse(null);

    try {
      const data = await askQuestionWithStreaming(question, (chunk) => {
        setAnswer((prev) => prev + chunk);
      });

      setRawResponse(data);
    } catch (err) {
      let errorMessage = "Something went wrong.";

      if (err instanceof APIError) {
        if (err.status === 422) {
          errorMessage = "Please enter a valid question.";
        } else if (err.status === 504) {
          errorMessage = "Request timed out. Try a simpler question.";
        } else if (err.status === 502) {
          errorMessage = `Backend error: ${err.message}`;
        } else if (err.status === 500) {
          errorMessage = "Server configuration error. Check backend logs.";
        } else {
          errorMessage = `API Error (${err.status}): ${err.message}`;
        }
      } else if (err instanceof Error) {
        errorMessage = err.message;
      }

      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (question.trim() && !loading) {
        handleSubmit(e as unknown as React.FormEvent);
      }
    }
  }

  return (
    <main className="app">
      <header className="header">
        <div>
          <h1>LLM Playground</h1>
          <p>Local RAG experimentation environment</p>
        </div>
        <span className="status">
          <span className="status-dot" />
          Playground
        </span>
      </header>

      <section className="workspace">
        <div className="chat-panel">
          <div className="panel-heading">
            <h2>Chat</h2>
            <span>Ask your documents</span>
          </div>

          <div className="conversation">
            {!answer && !loading && !error && (
              <div className="empty-state">
                <div className="empty-state-icons">
                  <Lightbulb size={48} className="icon" />
                  <BookOpen size={48} className="icon" />
                  <Search size={48} className="icon" />
                </div>
                <h3>What would you like to know?</h3>
                <p>
                  Ask a question and your local RAG
                  pipeline will generate an answer.
                </p>
              </div>
            )}

            {answer && (
              <div className="message">
                <div className="message-label">Assistant</div>
                <div className="answer">{answer}</div>
              </div>
            )}

            {loading && (
              <div className="loading">
                Generating response...
              </div>
            )}

            {error && (
              <div className="error">{error}</div>
            )}
          </div>

          <form onSubmit={handleSubmit} className="input-area">
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask something about your documents..."
              rows={3}
              disabled={loading}
            />

            <div className="input-footer">
              <span>Local LLM · RAG</span>
              <button
                type="submit"
                disabled={loading || !question.trim()}
              >
                {loading ? "Thinking..." : "Send question"}
              </button>
            </div>
          </form>
        </div>

        <aside className="response-panel">
          <div className="panel-heading">
            <h2>Response inspector</h2>
            <span>Raw API output</span>
          </div>

          {rawResponse ? (
            <pre className="json-viewer">
              {JSON.stringify(rawResponse, null, 2)}
            </pre>
          ) : (
            <div className="inspector-empty">
              JSON responses will appear here.
            </div>
          )}
        </aside>
      </section>
    </main>
  );
}

export default App;

