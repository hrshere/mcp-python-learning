import type { ReactNode } from "react";

const glyphs = {
  plus: <path d="M12 5v14M5 12h14" />,
  more: <><circle cx="5" cy="12" r="1.5" /><circle cx="12" cy="12" r="1.5" /><circle cx="19" cy="12" r="1.5" /></>,
  compose: <><path d="M12 5H6a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-6" /><path d="m10 14 1-4 7-7 3 3-7 7-4 1z" /></>,
  brand: <><path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z" /></>,
  chat: <path d="M4 4h16v12H9l-5 4z" />,
  document: <><path d="M6 3h9l4 4v14H6z" /><path d="M15 3v5h4M9 12h7M9 16h7" /></>,
  search: <><circle cx="10.5" cy="10.5" r="6.5" /><path d="m16 16 5 5" /></>,
  list: <><path d="M9 6h11M9 12h11M9 18h11" /><path d="M4 6h1M4 12h1M4 18h1" /></>,
  mic: <><rect x="9" y="2" width="6" height="13" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v4M8 22h8" /></>,
  voice: <><path d="M3 10v4M7 6v12M11 3v18M15 7v10M19 5v14M23 10v4" /></>,
  send: <><path d="M12 20V4M5 11l7-7 7 7" /></>,
  sun: <><circle cx="12" cy="12" r="4" /><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2" /></>,
  menu: <path d="M3 6h18M3 12h18M3 18h18" />,
  chevron: <path d="m9 5 7 7-7 7" />,
  close: <path d="M5 5l14 14M19 5 5 19" />,
  arrow: <><path d="M4 12h15M13 6l6 6-6 6" /></>,
  attach: <path d="m8 12 6-6a4 4 0 0 1 6 6l-8 8a6 6 0 0 1-8-8l9-9" />,
} satisfies Record<string, ReactNode>;

export type IconName = keyof typeof glyphs;

export function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24"
    fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round"
    strokeLinejoin="round">{glyphs[name]}</svg>;
}
