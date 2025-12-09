"""
Internationalization (i18n) service for multi-language support.
"""

import json
import os
from typing import Dict, Any, Optional
from pathlib import Path


class I18nService:
  """Service for handling multi-language translations."""

  def __init__(self):
    self.translations: Dict[str, Dict[str, str]] = {}
    self.supported_languages = ["en", "ml", "hi", "ta"]
    self._load_translations()

  def _load_translations(self):
    """Load all translation files from the translations directory."""
    translations_dir = Path(__file__).parent.parent / "translations"

    for lang in self.supported_languages:
      translation_file = translations_dir / f"{lang}.json"
      if translation_file.exists():
        with open(translation_file, "r", encoding="utf-8") as f:
          self.translations[lang] = json.load(f)
      else:
        print(f"Warning: Translation file for '{lang}' not found at {translation_file}")
        self.translations[lang] = {}

  def get_text(self, key: str, language: str = "en", **kwargs) -> str:
    """
    Get translated text for a given key and language.

    Args:
      key: Translation key
      language: Language code (en, ml, hi, ta)
      **kwargs: Format arguments for string interpolation

    Returns:
      Translated text with format arguments applied
    """
    # Fallback to English if language not supported
    if language not in self.translations:
      language = "en"

    # Get translation
    text = self.translations[language].get(key, self.translations["en"].get(key, key))

    # Apply format arguments if provided
    if kwargs:
      try:
        text = text.format(**kwargs)
      except KeyError as e:
        print(f"Warning: Missing format key {e} for translation '{key}'")

    return text

  def get_language_name(self, lang_code: str, in_language: str = "en") -> str:
    """Get the native name of a language."""
    language_names = {
      "en": {
        "en": "English",
        "ml": "Malayalam",
        "hi": "Hindi",
        "ta": "Tamil"
      },
      "ml": {
        "en": "English",
        "ml": "മലയാളം",
        "hi": "हिंदी",
        "ta": "தமிழ்"
      },
      "hi": {
        "en": "English",
        "ml": "Malayalam",
        "hi": "हिंदी",
        "ta": "Tamil"
      },
      "ta": {
        "en": "English",
        "ml": "Malayalam",
        "hi": "Hindi",
        "ta": "தமிழ்"
      }
    }

    return language_names.get(in_language, language_names["en"]).get(lang_code, lang_code)

  def is_supported(self, language: str) -> bool:
    """Check if a language is supported."""
    return language in self.supported_languages


# Global instance
i18n_service = I18nService()


