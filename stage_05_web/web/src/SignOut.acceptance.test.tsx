// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";
import { App } from "./App";
import { serverConfig } from "./testConfig";

vi.mock("./api", async (importOriginal) => ({
  ...await importOriginal<typeof import("./api")>(),
  api: {
    config: vi.fn(), chats: vi.fn(), chat: vi.fn(), create: vi.fn(), send: vi.fn(),
    source: vi.fn(), doctors: vi.fn(), signIn: vi.fn(), signOut: vi.fn(), session: vi.fn(),
    patients: vi.fn(), patient: vi.fn(), patientChats: vi.fn(),
  },
}));

const doctors = [
  { id: "doctor-mira", display_name: "Dr. Mira" },
  { id: "doctor-arjun", display_name: "Dr. Arjun" },
];

beforeEach(() => {
  // jsdom does not implement the browser's native modal dialog methods.
  if (!HTMLDialogElement.prototype.showModal) {
    HTMLDialogElement.prototype.showModal = function () { this.setAttribute("open", ""); };
    HTMLDialogElement.prototype.close = function () { this.removeAttribute("open"); };
  }
  const storage = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => { storage.set(key, value); },
    removeItem: (key: string) => { storage.delete(key); },
  });
  vi.stubGlobal("matchMedia", vi.fn(() => ({
    matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn(),
  })));
  vi.mocked(api.config).mockImplementation(async (locale) => {
    const config = serverConfig(locale);
    return { ...config, features: { ...config.features, new_chat: true, starting_points: true } };
  });
  vi.mocked(api.doctors).mockResolvedValue({ items: doctors });
  vi.mocked(api.signIn).mockImplementation(async (id) => ({
    access_token: `token-${id}`, token_type: "bearer",
    doctor: doctors.find((doctor) => doctor.id === id)!,
    workspace: { id: `workspace-${id}`, name: `Workspace ${id}` },
  }));
  vi.mocked(api.signOut).mockResolvedValue(undefined);
  vi.mocked(api.chats).mockResolvedValue({ items: [] });
  vi.mocked(api.patients).mockResolvedValue({ items: [] });
});

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  vi.unstubAllGlobals();
});

async function signIn(user: ReturnType<typeof userEvent.setup>, id: string) {
  await user.selectOptions(await screen.findByRole("combobox", { name: "Choose a demo doctor" }), id);
  await user.click(screen.getByRole("button", { name: "Sign in to demo" }));
  await screen.findByTestId("message-input");
}

describe("sign out confirmation", () => {
  it("cancels without revoking the session or losing the draft", async () => {
    const user = userEvent.setup();
    render(<App />);
    await signIn(user, "doctor-mira");
    await user.type(screen.getByTestId("message-input"), "Unsent fictional draft");
    await user.click(screen.getByRole("button", { name: "Sign out" }));
    const dialog = screen.getByRole("dialog");
    await user.click(within(dialog).getByRole("button", { name: /cancel/i }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect((screen.getByTestId("message-input") as HTMLTextAreaElement).value).toBe("Unsent fictional draft");
    expect(api.signOut).not.toHaveBeenCalled();
    await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("button", { name: "Sign out" })));
  });

  it("dismisses with Escape and restores focus", async () => {
    const user = userEvent.setup();
    render(<App />);
    await signIn(user, "doctor-mira");
    const trigger = screen.getByRole("button", { name: "Sign out" });
    await user.click(trigger);
    expect(screen.getByRole("dialog")).toBeTruthy();
    // Browsers turn Escape into a cancel event on a modal dialog.
    fireEvent(screen.getByRole("dialog"), new Event("cancel", { cancelable: true }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(api.signOut).not.toHaveBeenCalled();
    await waitFor(() => expect(document.activeElement).toBe(trigger));
  });

  it("clears the first workspace before another doctor signs in", async () => {
    const user = userEvent.setup();
    render(<App />);
    await signIn(user, "doctor-mira");
    await user.type(screen.getByTestId("message-input"), "Private fictional draft");
    await user.click(screen.getByRole("button", { name: "Sign out" }));
    const dialog = screen.getByRole("dialog");
    expect(api.signOut).not.toHaveBeenCalled();
    await user.click(within(dialog).getByRole("button", { name: "Sign out" }));
    await screen.findByRole("combobox", { name: "Choose a demo doctor" });
    expect(api.signOut).toHaveBeenCalledTimes(1);
    expect(screen.queryByTestId("message-input")).toBeNull();
    await signIn(user, "doctor-arjun");
    expect((screen.getByTestId("message-input") as HTMLTextAreaElement).value).toBe("");
    expect(screen.queryByText("Private fictional draft")).toBeNull();
    expect(api.signIn).toHaveBeenCalledWith("doctor-arjun");
  });
});
