import catalog from "../../backend/app/data/ui_catalog.json";
import type { Locale, UIConfig } from "./contracts";

// The versioned catalog is only a startup reference when the API is offline.
export function fallbackConfig(locale: Locale): UIConfig {
  const translation = catalog.translations[locale];
  return {
    version: catalog.version,
    locale,
    default_locale: catalog.default_locale,
    locales: catalog.locales,
    themes: catalog.themes,
    default_theme: catalog.default_theme,
    features: {
      new_chat: false,
      starting_points: false,
      attachments: false,
      dictation: false,
      live_voice: false,
      patient_linking: false,
      source_viewer: false,
      theme_switcher: catalog.features.theme_switcher,
      language_switcher: catalog.features.language_switcher,
    },
    labels: translation.labels,
    starting_points: translation.starting_points,
  } as UIConfig;
}
