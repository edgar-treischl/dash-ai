
const API_BASE_URL = import.meta.env.VITE_API_URL || "";

export interface QueryRequest {
  question: string;
}

export interface QueryResponse {
  answer?: string;
  chunk?: string;
  response?: string;
  [key: string]: unknown;
}

export class APIError extends Error {
  status: number;
  detail: unknown;
  
  constructor(
    status: number,
    detail: unknown
  ) {
    super(
      typeof detail === "string"
        ? detail
        : typeof detail === "object" && detail !== null && "message" in detail
          ? String(detail.message)
          : "API error"
    );
    this.status = status;
    this.detail = detail;
  }
}

export async function askQuestionWithStreaming(
  question: string,
  onChunk: (chunk: string) => void
): Promise<QueryResponse> {
  const result = await fetch(`${API_BASE_URL}/api/query/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ question }),
  });

  if (!result.ok) {
    let detail: unknown;
    try {
      const json = await result.json();
      detail = json.detail || json;
    } catch {
      detail = result.statusText;
    }

    throw new APIError(result.status, detail);
  }

  // Parse Server-Sent Events stream with real-time callbacks
  if (!result.body) {
    throw new Error("No response body");
  }

  const reader = result.body.getReader();
  const decoder = new TextDecoder();
  let fullChunk = "";
  let completeResponse: QueryResponse = {};

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      fullChunk += decoder.decode(value, { stream: true });
      const lines = fullChunk.split("\n");
      fullChunk = lines[lines.length - 1]; // Keep incomplete line

      for (let i = 0; i < lines.length - 1; i++) {
        const line = lines[i].trim();
        if (line.startsWith("data: ")) {
          try {
            const data = JSON.parse(line.slice(6));
            if (data.chunk !== undefined) {
              onChunk(data.chunk);
              completeResponse.chunk = (completeResponse.chunk || "") + data.chunk;
            }
            if (data.error !== undefined) {
              throw new Error(data.error);
            }
            // Store raw data for inspector
            if (data.metadata !== undefined) {
              completeResponse = { ...completeResponse, ...data };
            }
          } catch (e) {
            if (e instanceof Error && e.message !== "Unexpected end of JSON input") {
              console.error("Error parsing SSE data:", e);
            }
          }
        }
      }
    }

    // Handle any remaining chunk
    if (fullChunk.trim().startsWith("data: ")) {
      try {
        const data = JSON.parse(fullChunk.trim().slice(6));
        if (data.chunk !== undefined) {
          onChunk(data.chunk);
          completeResponse.chunk = (completeResponse.chunk || "") + data.chunk;
        }
      } catch (e) {
        console.error("Error parsing final SSE data:", e);
      }
    }
  } finally {
    reader.releaseLock();
  }

  // Set answer field for backward compatibility
  if (completeResponse.chunk) {
    completeResponse.answer = completeResponse.chunk;
  }

  return completeResponse;
}

export async function askQuestion(
  question: string
): Promise<QueryResponse> {
  const result = await fetch(`${API_BASE_URL}/api/query/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ question }),
  });

  if (!result.ok) {
    let detail: unknown;
    try {
      const json = await result.json();
      detail = json.detail || json;
    } catch {
      detail = result.statusText;
    }

    throw new APIError(result.status, detail);
  }

  // Parse Server-Sent Events stream and reconstruct full response
  if (!result.body) {
    throw new Error("No response body");
  }

  const reader = result.body.getReader();
  const decoder = new TextDecoder();
  let fullChunk = "";
  let completeResponse: QueryResponse = {};

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      fullChunk += decoder.decode(value, { stream: true });
      const lines = fullChunk.split("\n");
      fullChunk = lines[lines.length - 1]; // Keep incomplete line

      for (let i = 0; i < lines.length - 1; i++) {
        const line = lines[i].trim();
        if (line.startsWith("data: ")) {
          try {
            const data = JSON.parse(line.slice(6));
            if (data.chunk !== undefined) {
              completeResponse.chunk = (completeResponse.chunk || "") + data.chunk;
            }
            if (data.error !== undefined) {
              throw new Error(data.error);
            }
            // Store raw data for inspector
            if (data.metadata !== undefined) {
              completeResponse = { ...completeResponse, ...data };
            }
          } catch (e) {
            if (e instanceof Error && e.message !== "Unexpected end of JSON input") {
              console.error("Error parsing SSE data:", e);
            }
          }
        }
      }
    }

    // Handle any remaining chunk
    if (fullChunk.trim().startsWith("data: ")) {
      try {
        const data = JSON.parse(fullChunk.trim().slice(6));
        if (data.chunk !== undefined) {
          completeResponse.chunk = (completeResponse.chunk || "") + data.chunk;
        }
      } catch (e) {
        console.error("Error parsing final SSE data:", e);
      }
    }
  } finally {
    reader.releaseLock();
  }

  // Set answer field for backward compatibility
  if (completeResponse.chunk) {
    completeResponse.answer = completeResponse.chunk;
  }

  return completeResponse;
}

