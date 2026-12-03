from typing import Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings


def find_duplicate(db: Session, latitude: float, longitude: float) -> Optional[dict]:
    """Nearest OPEN case within LOCATION_THRESHOLD metres, or None.
    Open means not RESOLVED and not CLOSED. Location check only for now."""
    row = db.execute(
        text(
            "SELECT case_id, "
            "ST_Distance(location, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography) AS dist "
            "FROM cases "
            "WHERE status NOT IN ('RESOLVED', 'CLOSED') "
            "AND ST_DWithin(location, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography, :r) "
            "ORDER BY dist LIMIT 1"
        ),
        {"lat": latitude, "lng": longitude, "r": settings.LOCATION_THRESHOLD},
    ).mappings().first()
    if not row:
        return None
    similarity = max(0.0, 1.0 - float(row["dist"]) / settings.LOCATION_THRESHOLD)
    return {"matched_case_id": row["case_id"], "location_similarity": round(similarity, 2)}

