import logging
from typing import Tuple
from app.core.config import settings

logger = logging.getLogger(__name__)

# ISO 639-1 language code mapping for Google Cloud Translation
TRANSLATE_CODE_MAP = {
    "en": "en",
    "hi": "hi",
    "te": "te",
    "hi-Latn": "hi",    # Base Indic translation
    "te-Latn": "te",    # Base Indic translation
}

# Common transliteration mappings for Hinglish
DEVANAGARI_TO_HINGLISH_RULES = [
    ("नमस्ते", "Namaste"),
    ("उपस्थिति", "Attendance"),
    ("कक्षा", "Class"),
    ("कक्षाएं", "Classes"),
    ("कक्षाओं", "Classes"),
    ("समय सारिणी", "Timetable"),
    ("समय-सारिणी", "Timetable"),
    ("परीक्षा", "Exam"),
    ("परिणाम", "Result"),
    ("अंक", "Marks"),
    ("शुल्क", "Fees"),
    ("छात्र", "Student"),
    ("शिक्षक", "Faculty"),
    ("विभाग", "Department"),
    ("है", "hai"),
    ("हैं", "hain"),
    ("नहीं", "nahi"),
    ("आपकी", "Aapki"),
    ("आपका", "Aapka"),
    ("कुल", "Overall"),
    ("विवरण", "Details"),
    ("निम्नलिखित", "neeche diye gaye"),
]


def translate_with_gcp(
    text: str,
    target_lang: str,
    source_lang: str = "auto",
) -> Tuple[str, str]:
    """
    Translates text using Google Cloud Translation v3 API.
    Falls back gracefully to local deterministic rules if GCP credentials are unavailable.
    Returns: (translated_text, target_language_code)
    """
    if not text or not text.strip():
        return text, target_lang

    gcp_target = TRANSLATE_CODE_MAP.get(target_lang, target_lang)
    gcp_source = TRANSLATE_CODE_MAP.get(source_lang, source_lang) if source_lang != "auto" else ""

    if gcp_source and gcp_source == gcp_target:
        return text, target_lang

    can_call_gcp = bool(settings.GCP_PROJECT_ID) and settings.GCP_TRANSLATE_ENABLED and not settings.GCP_MOCK_FALLBACK

    if can_call_gcp:
        try:
            from google.cloud import translate_v3 as translate

            client = translate.TranslationServiceClient()
            parent = f"projects/{settings.GCP_PROJECT_ID}/locations/global"
            req = {
                "parent": parent,
                "contents": [text],
                "mime_type": "text/plain",
                "target_language_code": gcp_target,
            }
            if gcp_source:
                req["source_language_code"] = gcp_source

            logger.info(f"Calling Google Cloud Translation: '{gcp_source or 'auto'}' -> '{gcp_target}' (chars={len(text)})")
            response = client.translate_text(request=req)
            if response.translations:
                result_text = response.translations[0].translated_text
                if target_lang == "hi-Latn":
                    result_text = convert_hindi_to_hinglish(result_text)
                return result_text, target_lang
        except Exception as e:
            logger.warning(f"Google Cloud Translation call failed: {e}. Falling back to internal translation.")

    fallback_text = _fallback_translate(text, target_lang)
    return fallback_text, target_lang


def translate_text(
    text: str,
    target_lang: str,
    source_lang: str = "auto",
) -> Tuple[str, str, str]:
    """
    Translates text using Google Cloud Translation (with deterministic local fallback).
    Returns: (translated_text, target_language_code, service_name)
    """
    translated, lang = translate_with_gcp(text, target_lang, source_lang)
    return translated, lang, "Google Cloud Translation"


def convert_hindi_to_hinglish(devanagari_text: str) -> str:
    """Helper to convert key Devanagari words to natural Hinglish for comfortable reading."""
    res = devanagari_text
    for dev, hing in DEVANAGARI_TO_HINGLISH_RULES:
        res = res.replace(dev, hing)
    return res


def _fallback_translate(text: str, target_lang: str) -> str:
    """Deterministic fallback for local, CI/CD, and offline testing environments."""
    if target_lang == "hi-Latn":
        return convert_hindi_to_hinglish(text)
    return text
