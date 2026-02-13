import { CardMetadata, DonePayload, QueryFilters } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface StreamCallbacks {
  onStart?: (queryId: string) => void;
  onToken: (token: string) => void;
  onDone: (payload: DonePayload) => void;
  onError: (message: string) => void;
}

export async function streamQuery(
  query: string,
  filters: Partial<QueryFilters> | null,
  callbacks: StreamCallbacks,
  signal?: AbortSignal
): Promise<void> {
  const body = JSON.stringify({
    query,
    filters: filters ?? undefined,
  });

  const response = await fetch(`${API_URL}/api/v1/query/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
    signal,
  });

  if (!response.ok) {
    callbacks.onError(`Server error: ${response.status} ${response.statusText}`);
    return;
  }

  if (!response.body) {
    callbacks.onError("No response body");
    return;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";

    for (const part of parts) {
      const lines = part.trim().split("\n");
      let eventType = "message";
      let dataLine = "";

      for (const line of lines) {
        if (line.startsWith("event: ")) eventType = line.slice(7).trim();
        else if (line.startsWith("data: ")) dataLine = line.slice(6).trim();
      }

      if (!dataLine) continue;

      try {
        const payload = JSON.parse(dataLine);
        if (eventType === "start") {
          callbacks.onStart?.(payload.query_id);
        } else if (eventType === "token") {
          callbacks.onToken(payload.text);
        } else if (eventType === "done") {
          callbacks.onDone(payload as DonePayload);
        } else if (eventType === "error") {
          callbacks.onError(payload.message ?? "Unknown error");
        }
      } catch {
        // malformed JSON — skip
      }
    }
  }
}

export async function fetchCards(): Promise<CardMetadata[]> {
  const res = await fetch(`${API_URL}/api/v1/cards`);
  if (!res.ok) throw new Error("Failed to fetch cards");
  return res.json();
}
