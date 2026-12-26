import type { ChatDetail, ChatSummary, ErrorResponse, Locale, SourcePreview, UIConfig } from "./contracts";

const base = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(public readonly status: number, public readonly code: string) {
    super(code);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(base + path, {
      ...options,
      headers: { ...(options.body ? { "Content-Type": "application/json" } : {}), ...options.headers },
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(0, "network_error");
  }
  if (!response.ok) {
    let body: Partial<ErrorResponse> = {};
    try { body = await response.json() as ErrorResponse; } catch { /* Non-JSON error response */ }
    throw new ApiError(response.status, body.error?.code || "service_error");
  }
  return await response.json() as T;
}

export const api = {
  source: (id: string, locale: Locale, signal?: AbortSignal) =>
    request<SourcePreview>(`/sources/${encodeURIComponent(id)}?locale=${encodeURIComponent(locale)}`, { signal }),
  config: (locale: Locale, signal?: AbortSignal) =>
    request<UIConfig>(`/ui-config?locale=${encodeURIComponent(locale)}`, { signal }),
  chats: (signal?: AbortSignal) => request<{ items: ChatSummary[] }>("/chats", { signal }),
  chat: (id: string, signal?: AbortSignal) =>
    request<ChatDetail>(`/chats/${encodeURIComponent(id)}`, { signal }),
  create: (first_message: string, locale: Locale) =>
    request<ChatDetail>("/chats", { method: "POST", body: JSON.stringify({ first_message, locale }) }),
  send: (id: string, text: string, locale: Locale) =>
    request<ChatDetail>(`/chats/${encodeURIComponent(id)}/messages`, {
      method: "POST", body: JSON.stringify({ text, locale }),
    }),
};
