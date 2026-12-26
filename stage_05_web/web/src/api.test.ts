import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";

afterEach(() => vi.unstubAllGlobals());

describe("chat request language", () => {
  it("includes the selected locale in both request bodies", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({}),
    });
    vi.stubGlobal("fetch", fetchMock);

    await api.create("Fictional question", "hi");
    await api.send("fictional-chat", "Follow-up", "hi");

    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({
      first_message: "Fictional question", locale: "hi",
    });
    expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toEqual({
      text: "Follow-up", locale: "hi",
    });
  });
});
