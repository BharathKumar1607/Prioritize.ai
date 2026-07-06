"""
Prioritize.ai — Pydantic Models

Defines the exact JSON schema that Gemini must return,
plus request/response models for the API.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import StrEnum
from typing import Optional

from pydantic import BaseModel, Field


# ── Enums ──────────────────────────────────────────────────────────────────────

class CategoryEnum(StrEnum):
    """Categories for citizen development requests."""
    ROADS_AND_TRANSPORT = "Roads & Transport"
    WATER_AND_SANITATION = "Water & Sanitation"
    ELECTRICITY = "Electricity"
    HEALTHCARE = "Healthcare"
    EDUCATION = "Education"
    HOUSING = "Housing"
    AGRICULTURE = "Agriculture"
    PUBLIC_SAFETY = "Public Safety"
    ENVIRONMENT = "Environment"
    DIGITAL_INFRASTRUCTURE = "Digital Infrastructure"
    WELFARE_SCHEMES = "Welfare Schemes"
    OTHER = "Other"


# ── Gemini Extraction Schema ──────────────────────────────────────────────────
# This is the EXACT schema Gemini must return via structured output.

class GeminiExtraction(BaseModel):
    """
    Structured data extracted by Gemini from citizen input.
    This schema is enforced via Gemini's response_schema parameter.
    """
    user_id: str = Field(
        description="A unique identifier for this submission, e.g. 'citizen_<random>'"
    )
    location_area: str = Field(
        description="The specific location, village, ward, or area mentioned in the request"
    )
    category: str = Field(
        description=(
            "Classify into exactly one of: Roads & Transport, Water & Sanitation, "
            "Electricity, Healthcare, Education, Housing, Agriculture, "
            "Public Safety, Environment, Digital Infrastructure, Welfare Schemes, Other"
        )
    )
    urgency_score: int = Field(
        ge=1, le=5,
        description=(
            "Urgency on a 1-5 scale: "
            "1=Low/informational, 2=Minor inconvenience, 3=Moderate impact, "
            "4=Serious/affecting many, 5=Critical/life-threatening emergency"
        )
    )
    summary: str = Field(
        description="A concise one-line summary of the citizen's development request"
    )


# ── API Request Models ─────────────────────────────────────────────────────────

class TextSubmission(BaseModel):
    """Request body for text-based submissions."""
    text: str = Field(
        ...,
        min_length=10,
        max_length=5000,
        description="The citizen's development request in plain text",
        json_schema_extra={"examples": [
            "Our village Rampur has no clean drinking water. The borewell broke "
            "3 months ago and 200 families are affected. Children are falling sick."
        ]}
    )


# ── API Response Models ────────────────────────────────────────────────────────

class SubmissionResponse(BaseModel):
    """Response returned after a successful submission."""
    id: str = Field(description="Firestore document ID")
    user_id: str
    location_area: str
    category: str
    urgency_score: int
    summary: str
    input_type: str = Field(description="'text' or 'audio'")
    raw_text: str = Field(description="Original text or transcription")
    status: str = "new"
    created_at: str

    class Config:
        json_schema_extra = {
            "example": {
                "id": "abc123",
                "user_id": "citizen_7f3a",
                "location_area": "Rampur, Block B",
                "category": "Water & Sanitation",
                "urgency_score": 4,
                "summary": "Broken borewell leaving 200 families without clean water for 3 months",
                "input_type": "text",
                "raw_text": "Our village Rampur has no clean drinking water...",
                "status": "new",
                "created_at": "2026-07-05T17:00:00Z"
            }
        }
