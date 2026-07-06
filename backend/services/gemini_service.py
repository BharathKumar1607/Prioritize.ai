"""
Prioritize.ai — Gemini AI Service

Processes citizen text and audio inputs through Google Gemini
to extract structured data matching the required JSON schema.
Falls back to mock responses when GEMINI_API_KEY is set to "mock".
"""

from __future__ import annotations

import json
import random
import string
import uuid
from typing import Optional

from backend.config import settings
from backend.models import GeminiExtraction

# ── System prompt tuned for Indian civic context ──────────────────────────────

SYSTEM_PROMPT = """You are an AI assistant for Prioritize.ai, a civic technology platform 
that helps Indian Members of Parliament (MPs) process and prioritize citizen 
development requests.

A citizen has submitted a development request. Your job is to analyze it and 
extract structured information.

Guidelines:
- location_area: Extract the specific area, village, ward, locality, or district 
  mentioned. If no specific location is mentioned, write "Not specified".
- category: Classify into EXACTLY ONE of these categories:
  Roads & Transport, Water & Sanitation, Electricity, Healthcare, Education, 
  Housing, Agriculture, Public Safety, Environment, Digital Infrastructure, 
  Welfare Schemes, Other
- urgency_score: Rate 1-5 based on:
  1 = Low priority / informational / suggestion
  2 = Minor inconvenience, not time-sensitive  
  3 = Moderate impact, affects daily life of some people
  4 = Serious issue affecting many people, needs prompt attention
  5 = Critical emergency, life-threatening, immediate action required
- summary: Write a concise, actionable one-line summary suitable for an MP's dashboard.
  Focus on WHAT the problem is and WHO is affected.
- user_id: Generate a unique citizen identifier in the format "citizen_" followed 
  by 8 random alphanumeric characters (e.g., "citizen_a3f8b2c1").

Be precise. Base your analysis strictly on the content provided."""

AUDIO_PROMPT = """The citizen has submitted an audio recording of their development request.
First, listen to and understand the full audio content.
Then extract the structured information as specified.
If the audio is in a regional Indian language (Hindi, Tamil, Telugu, Kannada, etc.), 
understand it and provide all extracted fields in English."""


def _generate_citizen_id() -> str:
    """Generate a random citizen ID like 'citizen_a3f8b2c1'."""
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return f"citizen_{suffix}"


# ── Mock Service (for testing without API key) ────────────────────────────────

_MOCK_RESPONSES = [
    GeminiExtraction(
        user_id=_generate_citizen_id(),
        location_area="Rampur, Block B",
        category="Water & Sanitation",
        urgency_score=4,
        summary="Broken borewell leaving 200 families without clean drinking water for 3 months"
    ),
    GeminiExtraction(
        user_id=_generate_citizen_id(),
        location_area="Sector 15, Noida",
        category="Roads & Transport",
        urgency_score=3,
        summary="Large potholes on main road causing accidents and traffic congestion"
    ),
    GeminiExtraction(
        user_id=_generate_citizen_id(),
        location_area="Jayanagar, Bangalore",
        category="Electricity",
        urgency_score=5,
        summary="Complete power outage in ward for 48+ hours affecting hospital and schools"
    ),
    GeminiExtraction(
        user_id=_generate_citizen_id(),
        location_area="Andheri East, Mumbai",
        category="Healthcare",
        urgency_score=4,
        summary="Primary health centre has no doctor for 6 months, 5000 residents unserved"
    ),
    GeminiExtraction(
        user_id=_generate_citizen_id(),
        location_area="Madurai South",
        category="Education",
        urgency_score=2,
        summary="Government school needs computer lab equipment for 300 students"
    ),
]


async def _mock_process(raw_text: str) -> GeminiExtraction:
    """Return a contextually plausible mock extraction for testing."""
    mock = random.choice(_MOCK_RESPONSES).model_copy()
    # Give each mock a fresh unique ID
    mock.user_id = _generate_citizen_id()
    return mock


# ── Real Gemini Service ───────────────────────────────────────────────────────

_client = None


def _get_client():
    """Lazy-initialize the Gemini client."""
    global _client
    if _client is None:
        from google import genai
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


async def process_text(raw_text: str) -> GeminiExtraction:
    """
    Send citizen text to Gemini and get back structured extraction.
    Uses response_schema to enforce the exact JSON shape.
    """
    if settings.is_mock_mode:
        print(f"[MOCK GEMINI] Processing text ({len(raw_text)} chars)")
        return await _mock_process(raw_text)

    client = _get_client()

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=f"Citizen's development request:\n\n{raw_text}",
        config={
            "system_instruction": SYSTEM_PROMPT,
            "response_mime_type": "application/json",
            "response_schema": GeminiExtraction,
        },
    )

    # Parse the structured response
    extraction = GeminiExtraction.model_validate_json(response.text)
    return extraction


async def process_audio(audio_bytes: bytes, mime_type: str) -> GeminiExtraction:
    """
    Send citizen audio to Gemini for transcription + structured extraction.
    Gemini handles transcription and data extraction in a single call.
    
    Supported mime types: audio/wav, audio/mp3, audio/mpeg, audio/ogg, audio/webm
    """
    if settings.is_mock_mode:
        print(f"[MOCK GEMINI] Processing audio ({len(audio_bytes)} bytes, {mime_type})")
        return await _mock_process("(mock audio transcription)")

    from google.genai import types

    client = _get_client()

    # Create an inline audio part
    audio_part = types.Part.from_bytes(
        data=audio_bytes,
        mime_type=mime_type,
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[audio_part, AUDIO_PROMPT],
        config={
            "system_instruction": SYSTEM_PROMPT,
            "response_mime_type": "application/json",
            "response_schema": GeminiExtraction,
        },
    )

    extraction = GeminiExtraction.model_validate_json(response.text)
    return extraction
