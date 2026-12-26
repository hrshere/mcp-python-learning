// @vitest-environment jsdom
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";
import { App } from "./App";
import type { ChatDetail, Locale, UIConfig } from "./contracts";
import { fallbackConfig } from "./fallback";

vi.mock("./api", async (importOriginal) => ({
  ...await importOriginal<typeof import("./api")>(),
  api: {
    config: vi.fn(), chats: vi.fn(), chat: vi.fn(), create: vi.fn(), send: vi.fn(), source: vi.fn(),
    doctors: vi.fn(), signIn: vi.fn(), signOut: vi.fn(), session: vi.fn(),
  },
}));

function config(locale: Locale): UIConfig {
  const value = fallbackConfig(locale);
  return {
    ...value,
    features: { ...value.features, new_chat: true, starting_points: true, source_viewer: true },
  };
}

const chat: ChatDetail = {
  id: "fictional-chat",
  title: "A fictional question",
  context: "general",
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
  messages: [
    { id: "d1", role: "doctor", text: "A fictional question", created_at: "2026-01-01T00:00:00Z", is_mock: false, sources: [] },
    { id: "a1", role: "assistant", text: "A mock reply", created_at: "2026-01-01T00:00:00Z", is_mock: true,
      suggested_questions: ["A suggested question"], sources: [{ source_id: "workspace-guide", page_number: 1, label: "Guide" }] },
  ],
};

const demoSession = {
  access_token: "fictional-token", token_type: "bearer" as const,
  doctor: { id: "doctor-mira", display_name: "Dr. Mira" },
  workspace: { id: "workspace-mira", name: "Mira workspace" },
};

async function renderWorkspace() {
  const user = userEvent.setup();
  render(<App />);
  await user.selectOptions(await screen.findByRole("combobox", { name: "Choose a demo doctor" }), "doctor-mira");
  await user.click(screen.getByRole("button", { name: "Sign in to demo" }));
  await screen.findByTestId("message-input");
}

beforeEach(() => {
  // jsdom lacks native modal dialog methods.
  if (!HTMLDialogElement.prototype.showModal) {
    HTMLDialogElement.prototype.showModal = function () { this.setAttribute("open", ""); };
    HTMLDialogElement.prototype.close = function () { this.removeAttribute("open"); };
  }
  const storage = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => { storage.set(key, value); },
    removeItem: (key: string) => { storage.delete(key); },
    clear: () => storage.clear(),
  });
  vi.stubGlobal("matchMedia", vi.fn(() => ({
    matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn(),
  })));
  vi.mocked(api.config).mockImplementation(async (locale) => config(locale));
  vi.mocked(api.doctors).mockResolvedValue({ items: [demoSession.doctor] });
  vi.mocked(api.signIn).mockResolvedValue(demoSession);
  vi.mocked(api.signOut).mockResolvedValue(undefined);
  vi.mocked(api.chats).mockResolvedValue({ items: [] });
  vi.mocked(api.create).mockResolvedValue(chat);
  vi.mocked(api.source).mockResolvedValue({
    id: "workspace-guide", title: "Fictional guide",
    pages: [{ page_number: 1, text: "Fictional source text" }],
  });
  vi.mocked(api.send).mockResolvedValue({
    ...chat,
    messages: [
      ...chat.messages,
      { id: "d2", role: "doctor", text: "A suggested question", created_at: chat.created_at, is_mock: false, sources: [] },
      { id: "a2", role: "assistant", text: "Another mock reply", created_at: chat.created_at, is_mock: true, sources: [] },
    ],
  });
});

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  vi.unstubAllGlobals();
});

describe("workspace interactions", () => {
  it("clears the conversation when signing out", async () => {
    const user = userEvent.setup();
    await renderWorkspace();
    await user.type(screen.getByTestId("message-input"), "A fictional question");
    await user.click(screen.getByTestId("send-message"));
    await screen.findByText("A mock reply");
    await user.click(screen.getByRole("button", { name: "Sign out" }));
    const dialog = await screen.findByRole("dialog", { name: "Sign out of this workspace?" });
    await user.click(within(dialog).getByRole("button", { name: "Sign out" }));
    await screen.findByRole("combobox", { name: "Choose a demo doctor" });
    expect(api.signOut).toHaveBeenCalled();
    expect(screen.queryByText("A mock reply")).toBeNull();
    expect(screen.queryByTestId("message-input")).toBeNull();
  });

  it("returns to sign in when the session expires", async () => {
    await renderWorkspace();
    window.dispatchEvent(new Event("clinical-session-expired"));
    expect(await screen.findByText("Your session has ended. Sign in again to continue.")).toBeTruthy();
    expect(screen.queryByTestId("message-input")).toBeNull();
  });
  it("opens the cited page and returns to the same conversation draft", async () => {
    const user = userEvent.setup();
    await renderWorkspace();
    await screen.findByTestId("starting-point-explore_topic");
    await user.type(screen.getByTestId("message-input"), "A fictional question");
    await user.click(screen.getByTestId("send-message"));
    const link = await screen.findByRole("button", { name: /View source.*Guide/i });
    await user.type(screen.getByTestId("message-input"), "Unsent draft");
    await user.click(link);
    expect(await screen.findByText("Fictional source text")).toBeTruthy();
    expect(api.source).toHaveBeenCalledWith("workspace-guide", "en", expect.any(AbortSignal));
    await user.click(screen.getByRole("button", { name: "Return to chat" }));
    expect((screen.getByTestId("message-input") as HTMLTextAreaElement).value).toBe("Unsent draft");
    await waitFor(() => expect(document.activeElement).toBe(link));
  });

  it("offers a retry after a source service failure", async () => {
    vi.mocked(api.source).mockRejectedValueOnce(new Error("offline"));
    const user = userEvent.setup();
    await renderWorkspace();
    await screen.findByTestId("starting-point-explore_topic");
    await user.type(screen.getByTestId("message-input"), "A fictional question");
    await user.click(screen.getByTestId("send-message"));
    await user.click(await screen.findByRole("button", { name: /View source.*Guide/i }));
    await user.click(await screen.findByRole("button", { name: "Retry" }));
    expect(await screen.findByText("Fictional source text")).toBeTruthy();
  });
  it("prepares an editable starter without sending it", async () => {
    const user = userEvent.setup();
    await renderWorkspace();
    const starter = await screen.findByTestId("starting-point-explore_topic");
    await waitFor(() => expect((starter as HTMLButtonElement).disabled).toBe(false));
    await user.click(starter);
    expect((screen.getByTestId("message-input") as HTMLTextAreaElement).value).toBe("Help me explore [clinical topic].");
    expect(api.create).not.toHaveBeenCalled();
  });

  it("sends a new message and a suggested follow-up in the same chat", async () => {
    const user = userEvent.setup();
    await renderWorkspace();
    const send = await screen.findByTestId("send-message");
    await user.type(screen.getByTestId("message-input"), "A fictional question");
    await user.click(send);
    expect(await screen.findByText("A mock reply")).toBeTruthy();
    expect(api.create).toHaveBeenCalledWith("A fictional question", "en");
    await user.click(screen.getByRole("button", { name: "A suggested question" }));
    expect(await screen.findByText("Another mock reply")).toBeTruthy();
    expect(api.send).toHaveBeenCalledWith("fictional-chat", "A suggested question", "en");
  });

  it("applies theme and language preferences", async () => {
    const user = userEvent.setup();
    await renderWorkspace();
    const theme = await screen.findByTestId("theme-select");
    await user.click(document.querySelector("summary")!);
    await user.selectOptions(theme, "dark");
    expect(document.documentElement.dataset.theme).toBe("dark");
    await user.selectOptions(screen.getByTestId("language-select"), "hi");
    await waitFor(() => expect(document.documentElement.lang).toBe("hi"));
    expect(api.config).toHaveBeenCalledWith("hi", expect.any(AbortSignal));
  });

  it("sends the selected language for a new chat and its follow-up", async () => {
    const user = userEvent.setup();
    await renderWorkspace();
    await user.click(document.querySelector("summary")!);
    await user.selectOptions(await screen.findByTestId("language-select"), "hi");
    await waitFor(() => expect(api.config).toHaveBeenCalledWith("hi", expect.any(AbortSignal)));
    await screen.findByTestId("starting-point-explore_topic");
    await user.type(screen.getByTestId("message-input"), "A fictional question");
    await user.click(screen.getByTestId("send-message"));
    expect(await screen.findByText("A mock reply")).toBeTruthy();
    expect(api.create).toHaveBeenCalledWith("A fictional question", "hi");
    await user.click(screen.getByRole("button", { name: "A suggested question" }));
    expect(await screen.findByText("Another mock reply")).toBeTruthy();
    expect(api.send).toHaveBeenCalledWith("fictional-chat", "A suggested question", "hi");
  });

  it("keeps the draft when sending fails", async () => {
    vi.mocked(api.create).mockRejectedValueOnce(new Error("offline"));
    const user = userEvent.setup();
    await renderWorkspace();
    await screen.findByTestId("starting-point-explore_topic");
    await user.type(screen.getByTestId("message-input"), "Keep this draft");
    await user.click(screen.getByTestId("send-message"));
    await waitFor(() => expect(api.create).toHaveBeenCalled());
    expect((screen.getByTestId("message-input") as HTMLTextAreaElement).value).toBe("Keep this draft");
  });
});
