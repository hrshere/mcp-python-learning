import type { ChatDetail, ChatSummary, DemoDoctor, DemoSession, ErrorResponse, Locale, Patient, PatientCreate, Session, SourcePreview, UIConfig } from "./contracts";

const base = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/\/$/, "");
let token: string | null = null;
export function setSessionToken(value: string | null) { token = value; }

export class ApiError extends Error {
  constructor(public readonly status: number, public readonly code: string) {
    super(code);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const requestToken = token;
  let response: Response;
  try {
    response = await fetch(base + path, {
      ...options,
      headers: { ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(requestToken ? { Authorization: `Bearer ${requestToken}` } : {}), ...options.headers },
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(0, "network_error");
  }
  if (!response.ok) {
    if (response.status === 401 && requestToken && token === requestToken) {
      window.dispatchEvent(new Event("clinical-session-expired"));
    }
    let body: Partial<ErrorResponse> = {};
    try { body = await response.json() as ErrorResponse; } catch { /* Non-JSON error response */ }
    throw new ApiError(response.status, body.error?.code || "service_error");
  }
  if (response.status === 204) return undefined as T;
  return await response.json() as T;
}

export const api = {
  patients: (query = "", signal?: AbortSignal) => request<{ items: Patient[] }>(`/patients?query=${encodeURIComponent(query)}`, { signal }),
  patient: (id: string, signal?: AbortSignal) => request<Patient>(`/patients/${encodeURIComponent(id)}`, { signal }),
  registerPatient: (body: PatientCreate) => request<Patient>("/patients", { method: "POST", body: JSON.stringify(body) }),
  doctors: (signal?: AbortSignal) => request<{ items: DemoDoctor[] }>("/demo/doctors", { signal }),
  signIn: (doctor_id: string) => request<DemoSession>("/auth/demo-session", {
    method: "POST", body: JSON.stringify({ doctor_id }),
  }),
  session: () => request<Session>("/session"),
  signOut: () => request<void>("/session", { method: "DELETE" }),
  source: (id: string, locale: Locale, signal?: AbortSignal) =>
    request<SourcePreview>(`/sources/${encodeURIComponent(id)}?locale=${encodeURIComponent(locale)}`, { signal }),
  config: (locale: Locale, signal?: AbortSignal) =>
    request<UIConfig>(`/ui-config?locale=${encodeURIComponent(locale)}`, { signal }),
  chats: (signal?: AbortSignal) => request<{ items: ChatSummary[] }>("/chats?scope=general", { signal }),
  patientChats: (patientId: string, signal?: AbortSignal) =>
    request<{ items: ChatSummary[] }>(`/chats?patient_id=${encodeURIComponent(patientId)}`, { signal }),
  chat: (id: string, signal?: AbortSignal) =>
    request<ChatDetail>(`/chats/${encodeURIComponent(id)}`, { signal }),
  create: (first_message: string, locale: Locale, patient_id?: string) =>
    request<ChatDetail>("/chats", { method: "POST", body: JSON.stringify({ first_message, locale, patient_id }) }),
  reviseCaseReply: (id: string, answer_id: string, custom_answer?: string, locale?: Locale) =>
    request<ChatDetail>(`/chats/${encodeURIComponent(id)}/case-reply${locale ? `?locale=${encodeURIComponent(locale)}` : ""}`, {
      method: "POST", body: JSON.stringify({ answer_id, custom_answer }),
    }),
  send: (id: string, text: string, locale: Locale) =>
    request<ChatDetail>(`/chats/${encodeURIComponent(id)}/messages`, {
      method: "POST", body: JSON.stringify({ text, locale }),
    }),
};
