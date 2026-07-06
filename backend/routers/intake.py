"""
Prioritize.ai — Intake Router

POST /api/submit — Accepts text or audio citizen requests,
processes them through Gemini, and stores the structured result in Firestore.
"""

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from backend.config import settings
from backend.models import GeminiExtraction, SubmissionResponse, TextSubmission
from backend.services import gemini_service, firestore_service

router = APIRouter(prefix="/api", tags=["Intake"])

# Allowed audio MIME types
ALLOWED_AUDIO_TYPES = {
    "audio/wav",
    "audio/wave",
    "audio/x-wav",
    "audio/mp3",
    "audio/mpeg",
    "audio/ogg",
    "audio/webm",
    "audio/mp4",
    "audio/x-m4a",
}


@router.post(
    "/submit",
    response_model=SubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a citizen development request (text)",
    description=(
        "Accepts a plain-text citizen request, sends it to Gemini for "
        "structured extraction (location, category, urgency 1-5, summary), "
        "and saves the result to Firestore."
    ),
)
async def submit_text(body: TextSubmission):
    """
    Process a text-based citizen submission.
    
    1. Validate input text
    2. Send to Gemini → extract {user_id, location_area, category, urgency_score, summary}
    3. Store in Firestore
    4. Return the complete record
    """
    try:
        # Step 1: Gemini extraction
        extraction: GeminiExtraction = await gemini_service.process_text(body.text)

        # Step 2: Save to Firestore
        document = await firestore_service.create_request(
            extraction=extraction,
            input_type="text",
            raw_text=body.text,
        )

        return SubmissionResponse(**document)

    except Exception as e:
        print(f"[ERROR] Text submission failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process submission: {str(e)}",
        )


@router.post(
    "/submit/audio",
    response_model=SubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a citizen development request (audio)",
    description=(
        "Accepts an audio file of a citizen request, sends it to Gemini "
        "for transcription + structured extraction, and saves the result."
    ),
)
async def submit_audio(file: UploadFile = File(..., description="Audio file (WAV, MP3, OGG, WebM)")):
    """
    Process an audio-based citizen submission.
    
    1. Validate file type and size
    2. Send audio to Gemini → transcribe + extract structured data
    3. Store in Firestore
    4. Return the complete record
    """
    # ── Validate file type ─────────────────────────────────────────────────
    content_type = file.content_type or ""
    if content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Unsupported audio format: '{content_type}'. "
                f"Accepted: WAV, MP3, OGG, WebM"
            ),
        )

    # ── Read and validate size ─────────────────────────────────────────────
    audio_bytes = await file.read()
    if len(audio_bytes) > settings.max_audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"Audio file too large ({len(audio_bytes) / (1024*1024):.1f} MB). "
                f"Maximum allowed: {settings.max_audio_size_mb} MB"
            ),
        )

    if len(audio_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Audio file is empty",
        )

    try:
        # Step 1: Gemini transcription + extraction
        extraction: GeminiExtraction = await gemini_service.process_audio(
            audio_bytes=audio_bytes,
            mime_type=content_type,
        )

        # Step 2: Save to Firestore
        document = await firestore_service.create_request(
            extraction=extraction,
            input_type="audio",
            raw_text=f"(audio file: {file.filename}, {len(audio_bytes)} bytes)",
        )

        return SubmissionResponse(**document)

    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Audio submission failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process audio submission: {str(e)}",
        )
