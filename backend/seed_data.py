"""
Seed script: Populates Firestore (mock) with diverse test requests
to exercise the /dashboard grouping and Impact Score logic.

Run: python -m backend.seed_data
"""

import asyncio
from backend.models import GeminiExtraction
from backend.services import firestore_service


SEED_DATA = [
    # -- Rampur Water cluster (3 requests, high urgency) => should rank high --
    GeminiExtraction(
        user_id="citizen_seed_001",
        location_area="Rampur, Block B",
        category="Water & Sanitation",
        urgency_score=5,
        summary="No clean drinking water for 200 families, borewell broken for 3 months",
    ),
    GeminiExtraction(
        user_id="citizen_seed_002",
        location_area="Rampur, Block B",
        category="Water & Sanitation",
        urgency_score=4,
        summary="Open drainage overflowing near primary school, children falling ill",
    ),
    GeminiExtraction(
        user_id="citizen_seed_003",
        location_area="Rampur, Block B",
        category="Water & Sanitation",
        urgency_score=4,
        summary="Water tanker not arriving for past 2 weeks, villagers walking 3 km",
    ),

    # -- Jayanagar Electricity cluster (2 requests, critical) --
    GeminiExtraction(
        user_id="citizen_seed_004",
        location_area="Jayanagar, Bangalore",
        category="Electricity",
        urgency_score=5,
        summary="Complete power outage in ward for 48+ hours, hospital running on generator",
    ),
    GeminiExtraction(
        user_id="citizen_seed_005",
        location_area="Jayanagar, Bangalore",
        category="Electricity",
        urgency_score=5,
        summary="Frequent power cuts every day, students unable to study at night",
    ),

    # -- Noida Roads cluster (4 requests, moderate urgency) => high volume --
    GeminiExtraction(
        user_id="citizen_seed_006",
        location_area="Sector 15, Noida",
        category="Roads & Transport",
        urgency_score=3,
        summary="Large potholes on main road causing two-wheeler accidents",
    ),
    GeminiExtraction(
        user_id="citizen_seed_007",
        location_area="Sector 15, Noida",
        category="Roads & Transport",
        urgency_score=3,
        summary="Road near school completely waterlogged during monsoon",
    ),
    GeminiExtraction(
        user_id="citizen_seed_008",
        location_area="Sector 15, Noida",
        category="Roads & Transport",
        urgency_score=2,
        summary="No speed breakers near school zone, speeding vehicles are a risk",
    ),
    GeminiExtraction(
        user_id="citizen_seed_009",
        location_area="Sector 15, Noida",
        category="Roads & Transport",
        urgency_score=3,
        summary="Broken streetlights on entire stretch, unsafe for women at night",
    ),

    # -- Andheri Healthcare (1 request, high urgency) --
    GeminiExtraction(
        user_id="citizen_seed_010",
        location_area="Andheri East, Mumbai",
        category="Healthcare",
        urgency_score=4,
        summary="Primary health centre has no doctor for 6 months, 5000 residents unserved",
    ),

    # -- Madurai Education (1 request, low urgency) --
    GeminiExtraction(
        user_id="citizen_seed_011",
        location_area="Madurai South",
        category="Education",
        urgency_score=2,
        summary="Government school needs computer lab equipment for 300 students",
    ),

    # -- Rampur Roads (2 requests, moderate) => different category for same location --
    GeminiExtraction(
        user_id="citizen_seed_012",
        location_area="Rampur, Block B",
        category="Roads & Transport",
        urgency_score=3,
        summary="Main connecting road to district hospital has collapsed after rains",
    ),
    GeminiExtraction(
        user_id="citizen_seed_013",
        location_area="Rampur, Block B",
        category="Roads & Transport",
        urgency_score=4,
        summary="No bus service to the village, elderly cannot reach hospital",
    ),

    # -- Whitefield Digital Infra (2 requests, low urgency) --
    GeminiExtraction(
        user_id="citizen_seed_014",
        location_area="Whitefield, Bangalore",
        category="Digital Infrastructure",
        urgency_score=2,
        summary="No mobile network coverage in new residential area",
    ),
    GeminiExtraction(
        user_id="citizen_seed_015",
        location_area="Whitefield, Bangalore",
        category="Digital Infrastructure",
        urgency_score=1,
        summary="Request for public WiFi hotspot near bus stand",
    ),
]


async def seed():
    print("=" * 60)
    print("  Seeding test data...")
    print("=" * 60)

    for i, extraction in enumerate(SEED_DATA, start=1):
        doc = await firestore_service.create_request(
            extraction=extraction,
            input_type="text",
            raw_text=f"[SEED DATA #{i}] {extraction.summary}",
        )
        print(f"  [{i:02d}/{len(SEED_DATA)}] {doc['id']} | {extraction.category} | urgency={extraction.urgency_score} | {extraction.location_area}")

    print("=" * 60)
    print(f"  Done! Seeded {len(SEED_DATA)} requests.")
    print("  Now test: GET http://localhost:8000/api/dashboard")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(seed())
