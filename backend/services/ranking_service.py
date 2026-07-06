"""
Prioritize.ai -- Ranking / Intelligence Service

Groups citizen requests by (location_area, category), computes an
Impact Score for each group based on volume and average urgency,
and returns the top-N highest-priority development works.

Impact Score Formula:
    impact_score = (volume_weight * normalized_volume) + (urgency_weight * normalized_urgency)

Where:
    - normalized_volume = min(volume / MAX_VOLUME_CAP, 1.0) * 100
    - normalized_urgency = (avg_urgency / 5.0) * 100
    - volume_weight = 0.4 (more requests = bigger systemic problem)
    - urgency_weight = 0.6 (higher urgency = more critical)
"""

from __future__ import annotations

import math
from typing import Any


# -- Scoring Configuration ----------------------------------------------------

VOLUME_WEIGHT = 0.4       # How much request count matters
URGENCY_WEIGHT = 0.6      # How much average urgency matters
MAX_VOLUME_CAP = 10       # Volume at which the volume sub-score maxes out


# -- Core Intelligence ---------------------------------------------------------

def group_and_rank(
    requests: list[dict[str, Any]],
    top_n: int = 5,
) -> list[dict[str, Any]]:
    """
    Group requests by (location_area, category), compute Impact Score,
    and return the top N highest-priority development works.

    Args:
        requests: List of raw request documents from Firestore
        top_n: Number of top priority items to return (default 5)

    Returns:
        Sorted list of priority groups, each containing:
        - location_area, category, volume, avg_urgency, impact_score
        - representative_summary (from the highest-urgency request)
        - request_ids (list of individual request IDs in this group)
    """
    if not requests:
        return []

    # -- Step 1: Group by (location_area, category) ----------------------------
    groups: dict[tuple[str, str], list[dict]] = {}

    for req in requests:
        key = (
            req.get("location_area", "Unknown").strip().lower(),
            req.get("category", "Other").strip(),
        )
        if key not in groups:
            groups[key] = []
        groups[key].append(req)

    # -- Step 2: Score each group -----------------------------------------------
    scored_groups: list[dict[str, Any]] = []

    for (location_key, category), group_requests in groups.items():
        volume = len(group_requests)
        urgency_values = [r.get("urgency_score", 1) for r in group_requests]
        avg_urgency = sum(urgency_values) / len(urgency_values)
        max_urgency = max(urgency_values)

        # Normalized sub-scores (0-100 scale)
        volume_score = min(volume / MAX_VOLUME_CAP, 1.0) * 100
        urgency_score = (avg_urgency / 5.0) * 100

        # Weighted composite Impact Score
        impact_score = round(
            (VOLUME_WEIGHT * volume_score) + (URGENCY_WEIGHT * urgency_score),
            1,
        )

        # Pick the representative summary from the highest-urgency request
        best_request = max(group_requests, key=lambda r: r.get("urgency_score", 0))
        representative_summary = best_request.get("summary", "No summary available")

        # Use the original-case location from the best request
        display_location = best_request.get("location_area", location_key)

        # Collect all individual request IDs
        request_ids = [r.get("id", "") for r in group_requests]

        # Collect all unique summaries for context
        unique_summaries = list({r.get("summary", "") for r in group_requests})

        scored_groups.append({
            "location_area": display_location,
            "category": category,
            "volume": volume,
            "avg_urgency": round(avg_urgency, 2),
            "max_urgency": max_urgency,
            "impact_score": impact_score,
            "representative_summary": representative_summary,
            "all_summaries": unique_summaries[:5],   # Cap at 5 for readability
            "request_ids": request_ids,
        })

    # -- Step 3: Sort by impact_score descending, return top N -----------------
    scored_groups.sort(key=lambda g: g["impact_score"], reverse=True)

    # Add rank position
    for i, group in enumerate(scored_groups[:top_n], start=1):
        group["rank"] = i

    return scored_groups[:top_n]


def compute_single_score(urgency_score: int, volume: int = 1) -> float:
    """
    Compute the impact score for a single request or known group.
    Useful for quick scoring without the full grouping pipeline.
    """
    volume_score = min(volume / MAX_VOLUME_CAP, 1.0) * 100
    urgency_normalized = (urgency_score / 5.0) * 100
    return round(
        (VOLUME_WEIGHT * volume_score) + (URGENCY_WEIGHT * urgency_normalized),
        1,
    )
