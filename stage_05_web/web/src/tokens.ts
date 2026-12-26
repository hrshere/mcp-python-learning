import tokens from "../../../design/tokens.json";

export function applyTokens(): void {
  const style = document.documentElement.style;
  for (const theme of ["light", "dark"] as const) {
    for (const [name, value] of Object.entries(tokens.color[theme])) {
      style.setProperty(`--${theme}-${name}`, value);
    }
  }
  style.setProperty("--font-family", tokens.typography.family);
  for (const [name, value] of Object.entries(tokens.typography)) {
    if (typeof value === "string") continue;
    style.setProperty(`--${name}-size`, `${value.size}px`);
    style.setProperty(`--${name}-line`, `${value.lineHeight}px`);
    style.setProperty(`--${name}-weight`, String(value.weight));
  }
  for (const [name, value] of Object.entries(tokens.radius)) {
    style.setProperty(`--radius-${name}`, `${value}px`);
  }
  for (const value of tokens.spacing) style.setProperty(`--space-${value}`, `${value}px`);
}
