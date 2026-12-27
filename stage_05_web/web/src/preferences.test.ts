import { describe, expect, it } from "vitest";
import { serverConfig } from "./testConfig";
import { isSendable, resolveTheme, validLocale, validTheme } from "./preferences";

describe("workspace preferences", () => {
  it("accepts supported languages and defaults to English", () => {
    expect(validLocale("hi")).toBe("hi");
    expect(validLocale("en")).toBe("en");
    expect(validLocale("unsupported")).toBe("en");
    expect(validLocale(null)).toBe("en");
  });

  it("resolves system themes and respects explicit choices", () => {
    expect(validTheme("invalid")).toBe("system");
    expect(resolveTheme("system", true)).toBe("dark");
    expect(resolveTheme("system", false)).toBe("light");
    expect(resolveTheme("light", true)).toBe("light");
    expect(resolveTheme("dark", false)).toBe("dark");
  });

  it("accepts only messages within the API length limit", () => {
    expect(isSendable("   ")).toBe(false);
    expect(isSendable("  question  ")).toBe(true);
    expect(isSendable("x".repeat(8000))).toBe(true);
    expect(isSendable("x".repeat(8001))).toBe(false);
  });

  it("provides localized server labels and configurable features", () => {
    const english = serverConfig("en");
    const hindi = serverConfig("hi");
    expect(hindi.labels.heading).not.toBe(english.labels.heading);
    expect(english.features.new_chat).toBe(true);
    expect(english.features.starting_points).toBe(true);
    expect(english.features.live_voice).toBe(false);
    expect(english.features.theme_switcher).toBe(true);
  });
});
