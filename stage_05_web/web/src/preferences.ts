import type { Locale, Theme } from "./contracts";

export function validLocale(value: string | null): Locale {
  return value === "hi" ? "hi" : "en";
}

export function validTheme(value: string | null): Theme {
  return value === "light" || value === "dark" ? value : "system";
}

export function readPreference(key: string): string | null {
  try { return localStorage.getItem(key); } catch { return null; }
}

export function savePreference(key: string, value: string): void {
  try { localStorage.setItem(key, value); } catch { /* Storage may be unavailable */ }
}

export function resolveTheme(theme: Theme, systemDark: boolean): "light" | "dark" {
  return theme === "system" ? (systemDark ? "dark" : "light") : theme;
}

export function isSendable(text: string): boolean {
  const trimmed = text.trim();
  return trimmed.length > 0 && trimmed.length <= 8000;
}
