"""Load and validate the versioned UI catalog."""

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from .models import (
    FeatureFlags, Locale, LocaleOption, PATIENT_NAME_MAX_LENGTH, PATIENT_NUMBER_MAX_LENGTH,
    PatientConstraints, StartingPoint, Theme, UIConfig, UILabels,
)


class Translation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    labels: UILabels
    starting_points: list[StartingPoint]
    mock_reply: str
    patient_mock_reply: str
    suggested_questions: list[str] = Field(max_length=3)
    case_copy: "CaseCopy"


class CaseCopy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    intro: str
    patient_prefix: str
    next_prompt: str
    assessment_prefix: str
    unmatched: str
    finished: str


Translation.model_rebuild()


class Catalog(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: str
    default_locale: Locale
    locales: list[LocaleOption]
    themes: list[Theme]
    default_theme: Theme
    features: FeatureFlags
    translations: dict[Locale, Translation]


def load_catalog() -> Catalog:
    path = Path(__file__).parent / "data" / "ui_catalog.json"
    return Catalog.model_validate(json.loads(path.read_text(encoding="utf-8")))


def ui_config(catalog: Catalog, requested_locale: str | None) -> UIConfig:
    locale = resolve_locale(catalog, requested_locale)
    translation = catalog.translations[locale]
    return UIConfig(
        version=catalog.version,
        locale=locale,
        default_locale=catalog.default_locale,
        locales=catalog.locales,
        themes=catalog.themes,
        default_theme=catalog.default_theme,
        features=catalog.features,
        labels=translation.labels,
        starting_points=translation.starting_points,
        patient_constraints=PatientConstraints(
            display_name_max_length=PATIENT_NAME_MAX_LENGTH,
            local_patient_number_max_length=PATIENT_NUMBER_MAX_LENGTH,
        ),
    )


def resolve_locale(catalog: Catalog, requested_locale: str | None) -> Locale:
    if requested_locale in catalog.translations:
        return requested_locale
    return catalog.default_locale


def translation_for(catalog: Catalog, requested_locale: str | None) -> Translation:
    return catalog.translations[resolve_locale(catalog, requested_locale)]
