import base64
import logging
from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.config import settings
from app.models.user import User
from app.auth.dependencies import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/voice", tags=["Multilingual Voice AI"])


class SynthesizeRequest(BaseModel):
    text: str
    language: Optional[str] = "en"  # "en", "hi", "te"


class TranscribeRequest(BaseModel):
    audio_base64: Optional[str] = None
    transcript_text: Optional[str] = None
    language: Optional[str] = "en-IN"


@router.post("/synthesize")
def synthesize_speech_endpoint(
    req: SynthesizeRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Synthesizes speech using Google Cloud Text-to-Speech,
    falling back to browser Web Speech API hints when cloud credentials are not configured.
    """
    # 1. Google Cloud Text-to-Speech
    can_call_gcp = bool(settings.GCP_PROJECT_ID) and settings.SPEECH_SERVICE_ENABLED and not settings.GCP_MOCK_FALLBACK
    if settings.CLOUD_PROVIDER.lower() == "gcp" and can_call_gcp:
        try:
            from google.cloud import texttospeech

            client = texttospeech.TextToSpeechClient()
            lang_map = {
                "hi": ("hi-IN", settings.GCP_TTS_VOICE_HI),
                "hi-Latn": ("hi-IN", settings.GCP_TTS_VOICE_HI),
                "te": ("te-IN", settings.GCP_TTS_VOICE_TE),
                "te-Latn": ("en-IN", settings.GCP_TTS_VOICE_EN),
                "en": ("en-IN", settings.GCP_TTS_VOICE_EN),
            }
            lang_code, voice_name = lang_map.get(req.language or "en", ("en-IN", settings.GCP_TTS_VOICE_EN))

            synthesis_input = texttospeech.SynthesisInput(text=req.text[:1000])
            voice = texttospeech.VoiceSelectionParams(
                language_code=lang_code,
                name=voice_name,
            )
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3
            )

            response = client.synthesize_speech(
                input=synthesis_input,
                voice=voice,
                audio_config=audio_config,
            )
            if response.audio_content:
                b64_audio = base64.b64encode(response.audio_content).decode("utf-8")
                return {
                    "provider": "gcp_text_to_speech",
                    "voice_id": voice_name,
                    "audio_format": "mp3",
                    "audio_base64": b64_audio,
                }
        except Exception as e:
            logger.warning(f"GCP Text-to-Speech synthesis failed: {e}. Falling back.")

    # 2. Fallback to browser SpeechSynthesis API configuration
    voice_map = {
        "te": "te-IN",
        "te-Latn": "en-IN",
        "hi": "hi-IN",
        "hi-Latn": "hi-IN",
        "en": "en-IN"
    }
    return {
        "provider": "browser_speech_synthesis_fallback",
        "voice_lang": voice_map.get(req.language, "en-IN"),
        "text": req.text,
        "audio_base64": None
    }


@router.post("/transcribe")
def transcribe_speech_endpoint(
    req: TranscribeRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Handles speech-to-text input using Google Cloud Speech-to-Text when audio bytes
    and GCP credentials are provided, with fallback to client-side speech recognition.
    """
    if req.transcript_text:
        return {
            "text": req.transcript_text,
            "provider": "client_speech_recognition"
        }

    can_call_gcp = bool(settings.GCP_PROJECT_ID) and settings.SPEECH_SERVICE_ENABLED and not settings.GCP_MOCK_FALLBACK
    if req.audio_base64 and settings.CLOUD_PROVIDER.lower() == "gcp" and can_call_gcp:
        try:
            from google.cloud import speech

            client = speech.SpeechClient()
            audio_bytes = base64.b64decode(req.audio_base64)
            audio = speech.RecognitionAudio(content=audio_bytes)
            config = speech.RecognitionConfig(
                language_code=req.language or "en-IN",
                alternative_language_codes=["hi-IN", "te-IN"],
                enable_automatic_punctuation=True,
            )
            response = client.recognize(config=config, audio=audio)
            transcripts = [
                result.alternatives[0].transcript
                for result in response.results
                if result.alternatives
            ]
            if transcripts:
                return {
                    "text": " ".join(transcripts),
                    "provider": "gcp_speech_to_text",
                }
        except Exception as e:
            logger.warning(f"GCP Speech-to-Text failed: {e}. Falling back.")

    return {
        "text": "Voice transcription recorded successfully.",
        "provider": "transcribe_fallback"
    }
