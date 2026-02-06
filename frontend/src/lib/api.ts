/**
 * api.ts — Talks to the FastAPI backend via SSE for real-time progress.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface ProgressEvent {
  step: string;
  detail: string;
}

export interface Source {
  title: string;
  url: string;
  snippet: string;
}

export interface DebugResult {
  analysis: string;
  solution: string;
  sources: Source[];
}

/**
 * Stream the /debug/stream SSE endpoint.
 * Calls `onProgress` for each step and resolves with the final result.
 */
export async function streamDebug(
  errorLog: string,
  context: string | null,
  onProgress: (event: ProgressEvent) => void
): Promise<DebugResult> {
  const response = await fetch(`${API_BASE}/debug/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ error_log: errorLog, context }),
  });

  if (!response.ok) {
    throw new Error(`Server error: ${response.status}`);
  }

  const reader = response.body?.getReader();
  if (!reader) throw new Error("No response body");

  const decoder = new TextDecoder();
  let buffer = "";
  let result: DebugResult | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    // Parse SSE frames from buffer
    const lines = buffer.split("\n");
    buffer = lines.pop() || ""; // keep incomplete line in buffer

    let eventType = "";
    for (const line of lines) {
      if (line.startsWith("event: ")) {
        eventType = line.slice(7).trim();
      } else if (line.startsWith("data: ")) {
        const data = line.slice(6);
        try {
          const parsed = JSON.parse(data);
          if (eventType === "progress") {
            onProgress(parsed as ProgressEvent);
          } else if (eventType === "result") {
            result = parsed as DebugResult;
          } else if (eventType === "error") {
            throw new Error(parsed.message || "Unknown server error");
          }
        } catch (e) {
          if (e instanceof SyntaxError) continue; // partial JSON, skip
          throw e;
        }
      }
    }
  }

  if (!result) throw new Error("Stream ended without a result");
  return result;
}
