// Test-only representation of the configuration returned by FastAPI.
import catalog from "../../backend/app/data/ui_catalog.json";
import type { Locale, UIConfig } from "./contracts";

export function serverConfig(locale: Locale): UIConfig {
  const translation = catalog.translations[locale];
  return {
    version: catalog.version,
    locale,
    default_locale: catalog.default_locale,
    locales: catalog.locales,
    themes: catalog.themes,
    default_theme: catalog.default_theme,
    features: catalog.features,
    patient_constraints: { display_name_max_length: 120, local_patient_number_max_length: 64 },
    labels: translation.labels,
    starting_points: translation.starting_points,
  } as UIConfig;
}
