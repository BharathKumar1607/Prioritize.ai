"""
Prioritize.ai -- Dashboard Router (Intelligence Layer)

GET /api/dashboard   -- Fetches all requests, groups by (location_area, category),
                        computes Impact Scores, and returns top 5 priority works.
GET /api/requests    -- List raw requests with filters.
GET /api/requests/id -- Single request detail.
PATCH /api/requests/id/status -- Update request status.
GET /api/analytics   -- Aggregate statistics.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from backend.models import SubmissionResponse
from backend.services import firestore_service, ranking_service

router = APIRouter(prefix="/api", tags=["Dashboard"])


# -- Response Models -----------------------------------------------------------

class PriorityWork(BaseModel):
    """A grouped, scored development work item for the MP dashboard."""
    rank: int = Field(description="Priority rank (1 = highest)")
    location_area: str = Field(description="Location/area of the development need")
    category: str = Field(description="Category of development work")
    volume: int = Field(description="Number of citizen requests in this group")
    avg_urgency: float = Field(description="Average urgency score (1-5)")
    max_urgency: int = Field(description="Highest urgency score in the group")
    impact_score: float = Field(description="Computed Impact Score (0-100)")
    representative_summary: str = Field(description="Summary from the most urgent request")
    all_summaries: list[str] = Field(description="Unique summaries from constituent requests")
    request_ids: list[str] = Field(description="IDs of all requests in this group")

    class Config:
        json_schema_extra = {
            "example": {
                "rank": 1,
                "location_area": "Rampur, Block B",
                "category": "Water & Sanitation",
                "volume": 7,
                "avg_urgency": 4.14,
                "max_urgency": 5,
                "impact_score": 77.7,
                "representative_summary": "Broken borewell leaving 200 families without water",
                "all_summaries": ["Broken borewell...", "No clean water supply..."],
                "request_ids": ["abc123", "def456"],
            }
        }


class DashboardResponse(BaseModel):
    """Complete dashboard response with top priorities and metadata."""
    total_requests: int = Field(description="Total number of citizen requests in the system")
    total_groups: int = Field(description="Number of unique (location, category) groups")
    top_priorities: list[PriorityWork] = Field(description="Top 5 highest-impact development works")


class StatusUpdate(BaseModel):
    status: str


# -- Dashboard Intelligence Endpoint -------------------------------------------

@router.get(
    "/dashboard",
    response_model=DashboardResponse,
    summary="Get top 5 prioritized development works",
    description=(
        "Fetches all citizen requests from Firestore, groups them by "
        "(location_area, category), computes an Impact Score for each group "
        "using volume (40%) and average urgency (60%), and returns the "
        "top 5 highest-priority development works as a sorted list."
    ),
)
async def get_dashboard(
    top_n: int = Query(5, ge=1, le=50, description="Number of top priorities to return"),
):
    """
    Intelligence Layer -- Priority Dashboard

    Pipeline:
    1. Fetch ALL requests from Firestore
    2. Group by (location_area, category) -- identical issues in the same place
    3. For each group, compute:
       - volume: how many citizens reported this
       - avg_urgency: average urgency_score across the group
       - impact_score = 0.4 * normalized_volume + 0.6 * normalized_urgency
    4. Sort by impact_score descending
    5. Return top N results
    """
    # Step 1: Fetch all requests (no filters, no limit cap)
    all_requests = await firestore_service.list_requests(limit=10000)

    if not all_requests:
        return DashboardResponse(
            total_requests=0,
            total_groups=0,
            top_priorities=[],
        )

    # Step 2-4: Group, score, rank via the ranking service
    top_priorities = ranking_service.group_and_rank(
        requests=all_requests,
        top_n=top_n,
    )

    # Count total unique groups for metadata
    seen_groups = set()
    for req in all_requests:
        key = (
            req.get("location_area", "Unknown").strip().lower(),
            req.get("category", "Other").strip(),
        )
        seen_groups.add(key)

    return DashboardResponse(
        total_requests=len(all_requests),
        total_groups=len(seen_groups),
        top_priorities=top_priorities,
    )


# -- Raw Request Endpoints (unchanged) ----------------------------------------

@router.get(
    "/requests",
    response_model=list[SubmissionResponse],
    summary="List all requests with optional filters",
)
async def list_requests(
    category: Optional[str] = Query(None, description="Filter by category"),
    urgency: Optional[int] = Query(None, ge=1, le=5, description="Filter by urgency score"),
    request_status: Optional[str] = Query(None, alias="status", description="Filter by status"),
    sort_by: str = Query("urgency_score", description="Sort field"),
    limit: int = Query(50, ge=1, le=200, description="Max results"),
):
    """Return list of citizen requests for the MP dashboard."""
    results = await firestore_service.list_requests(
        category=category,
        urgency=urgency,
        status=request_status,
        sort_by=sort_by,
        limit=limit,
    )
    return results


@router.get(
    "/requests/{request_id}",
    response_model=SubmissionResponse,
    summary="Get a single request by ID",
)
async def get_request(request_id: str):
    """Fetch full details of a single citizen request."""
    doc = await firestore_service.get_request(request_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Request not found")
    return doc


@router.patch(
    "/requests/{request_id}/status",
    response_model=SubmissionResponse,
    summary="Update request status",
)
async def update_request_status(request_id: str, body: StatusUpdate):
    """MP action: change the status of a request."""
    valid_statuses = {"new", "under_review", "approved", "in_progress", "completed", "rejected"}
    if body.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status '{body.status}'. Must be one of: {', '.join(sorted(valid_statuses))}",
        )
    doc = await firestore_service.update_status(request_id, body.status)
    if doc is None:
        raise HTTPException(status_code=404, detail="Request not found")
    return doc


@router.get(
    "/analytics",
    summary="Get dashboard analytics",
)
async def get_analytics():
    """Return aggregate statistics: counts by category, urgency, and status."""
    return await firestore_service.get_analytics()
