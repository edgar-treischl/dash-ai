import { useState, useRef, useEffect } from "react";
import { Send } from "lucide-react";
import { askQuestionWithStreaming, APIError } from "../api/client";
import botIcon from "../assets/bot.svg";
import "../styles/Chat.css";

export type Exchange = {
  id: number;
  question: string;
  answer: string;
  error: string;
  pending: boolean;
};

export interface ChatProps {
  emptyStateIcon?: string;
  emptyStateTitle?: string;
  emptyStateDescription?: string;
  inputPlaceholder?: string;
  inputHint?: string;
}

export function Chat({
  emptyStateIcon = botIcon,
  emptyStateTitle = "What would you like to know?",
  emptyStateDescription = "Ask a question about your documents. Your answers will stay here.",
  inputPlaceholder = "Ask a question about your documents...",
  inputHint = "Enter to send, Shift+Enter for a new line",
}: ChatProps) {
  const [history, setHistory] = useState<Exchange[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const historyRef = useRef<HTMLDivElement>(null);
  const followAnswerRef = useRef(true);
  const requestPendingRef = useRef(false);
  const nextIdRef = useRef(0);

  useEffect(() => {
    const container = historyRef.current;
    if (container && followAnswerRef.current) {
      container.scrollTop = container.scrollHeight;
    }
  }, [history]);

  async function submitQuestion() {
    const submittedQuestion = question.trim();
    if (!submittedQuestion || requestPendingRef.current) return;

    requestPendingRef.current = true;
    followAnswerRef.current = true;
    const id = nextIdRef.current++;
    setQuestion("");
    setLoading(true);
    setHistory((prev) => [
      ...prev,
      { id, question: submittedQuestion, answer: "", error: "", pending: true },
    ]);

    try {
      await askQuestionWithStreaming(submittedQuestion, (chunk) => {
        setHistory((prev) =>
          prev.map((exchange) =>
            exchange.id === id
              ? { ...exchange, answer: exchange.answer + chunk }
              : exchange,
          ),
        );
      });
    } catch (err) {
      let errorMessage = "Something went wrong. Please try again.";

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

      setHistory((prev) =>
        prev.map((exchange) =>
          exchange.id === id ? { ...exchange, error: errorMessage } : exchange,
        ),
      );
    } finally {
      setHistory((prev) =>
        prev.map((exchange) =>
          exchange.id === id ? { ...exchange, pending: false } : exchange,
        ),
      );
      requestPendingRef.current = false;
      setLoading(false);
    }
  }

  return (
    <div className="chat-container">
      <div
        className="chat-history"
        ref={historyRef}
        role="region"
        aria-label="Conversation history"
        tabIndex={0}
        onScroll={(event) => {
          const container = event.currentTarget;
          followAnswerRef.current =
            container.scrollHeight - container.scrollTop - container.clientHeight < 64;
        }}
      >
        <div className="chat-content">
          {history.length === 0 && (
            <div className="chat-empty-state">
              <img
                src={emptyStateIcon}
                className="chat-welcome-bot"
                alt="AI assistant"
                width={96}
                height={96}
              />
              <h2>{emptyStateTitle}</h2>
              <p>{emptyStateDescription}</p>
            </div>
          )}

          {history.map((exchange) => (
            <article
              key={exchange.id}
              className="chat-exchange"
              aria-labelledby={`question-${exchange.id}`}
            >
              <h2 id={`question-${exchange.id}`} className="chat-question">
                {exchange.question}
              </h2>
              <div className="chat-answer-label">
                <img src={botIcon} alt="" width={28} height={28} />
                <span>AI answer</span>
              </div>
              <div className="chat-answer-content" aria-busy={exchange.pending}>
                {exchange.answer}
              </div>
              {exchange.pending && (
                <p className="chat-answer-status" role="status">
                  {exchange.answer ? "Writing answer..." : "Searching your documents..."}
                </p>
              )}
              {exchange.error && (
                <p className="chat-answer-error" role="alert">{exchange.error}</p>
              )}
            </article>
          ))}
        </div>
      </div>

      <form
        className="chat-composer"
        onSubmit={(event) => {
          event.preventDefault();
          void submitQuestion();
        }}
      >
        <div className="chat-input-wrapper">
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
            placeholder={inputPlaceholder}
            aria-label="Ask a question"
            aria-describedby="chat-input-hint"
            rows={2}
            className="chat-input-field"
          />
          <button
            type="submit"
            disabled={loading || !question.trim()}
            className="chat-send-button"
            aria-label="Send question"
          >
            <Send size={18} aria-hidden="true" />
          </button>
        </div>
        <p className="chat-input-hint" id="chat-input-hint">
          {inputHint}
        </p>
      </form>
    </div>
  );
}
