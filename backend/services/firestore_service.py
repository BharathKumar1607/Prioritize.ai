"""
Prioritize.ai — Firestore Service

Handles all Firestore CRUD operations for citizen requests.
Falls back to an in-memory store when Firebase credentials are set to "mock".
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from backend.config import settings, init_firestore
from backend.models import GeminiExtraction

# ── Firestore client (initialized on first use) ──────────────────────────────

_db = None
_initialized = False

# In-memory store for mock mode
_mock_store: dict[str, dict[str, Any]] = {}

COLLECTION_NAME = "requests"


def _get_db():
    """Lazy-initialize the Firestore client."""
    global _db, _initialized
    if not _initialized:
        _db = init_firestore()
        _initialized = True
    return _db


# ── CRUD Operations ──────────────────────────────────────────────────────────

async def create_request(
    extraction: GeminiExtraction,
    input_type: str,
    raw_text: str,
) -> dict[str, Any]:
    """
    Persist a processed citizen request to Firestore (or mock store).
    
    Args:
        extraction: Structured data from Gemini
        input_type: "text" or "audio"
        raw_text: Original text or "(audio file)" placeholder
    
    Returns:
        Complete document dict including generated ID and timestamps
    """
    doc_id = str(uuid.uuid4())[:8]
    now = datetime.now(timezone.utc).isoformat()

    document = {
        "id": doc_id,
        "user_id": extraction.user_id,
        "location_area": extraction.location_area,
        "category": extraction.category,
        "urgency_score": extraction.urgency_score,
        "summary": extraction.summary,
        "input_type": input_type,
        "raw_text": raw_text,
        "status": "new",
        "created_at": now,
        "updated_at": now,
    }

    db = _get_db()

    if db is None:
        # Mock mode: store in memory
        _mock_store[doc_id] = document
        print(f"[MOCK FIRESTORE] Saved request '{doc_id}' -> {extraction.category} | urgency={extraction.urgency_score}")
        _print_mock_store_summary()
    else:
        # Real Firestore: write document
        db.collection(COLLECTION_NAME).document(doc_id).set(document)
        print(f"[FIRESTORE] Saved request '{doc_id}'")

    return document


async def get_request(request_id: str) -> Optional[dict[str, Any]]:
    """Fetch a single request by ID."""
    db = _get_db()

    if db is None:
        return _mock_store.get(request_id)
    else:
        doc = db.collection(COLLECTION_NAME).document(request_id).get()
        return doc.to_dict() if doc.exists else None


async def list_requests(
    category: Optional[str] = None,
    urgency: Optional[int] = None,
    status: Optional[str] = None,
    sort_by: str = "urgency_score",
    limit: int = 50,
) -> list[dict[str, Any]]:
    """
    List requests with optional filters, sorted by urgency (descending).
    """
    db = _get_db()

    if db is None:
        # Mock mode: filter in-memory
        results = list(_mock_store.values())

        if category:
            results = [r for r in results if r["category"] == category]
        if urgency is not None:
            results = [r for r in results if r["urgency_score"] == urgency]
        if status:
            results = [r for r in results if r["status"] == status]

        # Sort by urgency descending, then by created_at descending
        results.sort(key=lambda r: (r.get("urgency_score", 0), r.get("created_at", "")), reverse=True)
        return results[:limit]
    else:
        # Real Firestore query
        query = db.collection(COLLECTION_NAME)

        if category:
            query = query.where("category", "==", category)
        if urgency is not None:
            query = query.where("urgency_score", "==", urgency)
        if status:
            query = query.where("status", "==", status)

        query = query.order_by("urgency_score", direction="DESCENDING")
        query = query.limit(limit)

        docs = query.stream()
        return [doc.to_dict() for doc in docs]


async def update_status(request_id: str, new_status: str) -> Optional[dict[str, Any]]:
    """Update the status of a request."""
    now = datetime.now(timezone.utc).isoformat()
    db = _get_db()

    if db is None:
        if request_id in _mock_store:
            _mock_store[request_id]["status"] = new_status
            _mock_store[request_id]["updated_at"] = now
            return _mock_store[request_id]
        return None
    else:
        doc_ref = db.collection(COLLECTION_NAME).document(request_id)
        doc = doc_ref.get()
        if not doc.exists:
            return None
        doc_ref.update({"status": new_status, "updated_at": now})
        return doc_ref.get().to_dict()


async def get_analytics() -> dict[str, Any]:
    """Return aggregate statistics for the dashboard."""
    db = _get_db()

    if db is None:
        docs = list(_mock_store.values())
    else:
        docs = [doc.to_dict() for doc in db.collection(COLLECTION_NAME).stream()]

    if not docs:
        return {"total": 0, "by_category": {}, "by_urgency": {}, "by_status": {}}

    by_category: dict[str, int] = {}
    by_urgency: dict[int, int] = {}
    by_status: dict[str, int] = {}

    for doc in docs:
        cat = doc.get("category", "Other")
        by_category[cat] = by_category.get(cat, 0) + 1

        urg = doc.get("urgency_score", 1)
        by_urgency[urg] = by_urgency.get(urg, 0) + 1

        st = doc.get("status", "new")
        by_status[st] = by_status.get(st, 0) + 1

    return {
        "total": len(docs),
        "by_category": by_category,
        "by_urgency": by_urgency,
        "by_status": by_status,
    }


def _print_mock_store_summary():
    """Print a quick summary of the mock store for debugging."""
    count = len(_mock_store)
    print(f"   [STORE] Mock store now has {count} request(s)")
