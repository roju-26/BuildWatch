import json

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.enums import DebrisCategory

_ALLOWED = {c.value for c in DebrisCategory}


def save_detections(db: Session, case_id: str, ai: dict) -> None:
    """Stores the AI main category and detections for a new case. Caller commits."""
    category = ai.get("primary_category") or None
    if category in _ALLOWED:
        db.execute(
            text("UPDATE cases SET primary_category = :p WHERE case_id = :c"),
            {"p": category, "c": case_id},
        )
    image_id = db.execute(
        text(
            "SELECT id FROM case_images WHERE case_id = :c "
            "AND image_type = 'ORIGINAL' ORDER BY id LIMIT 1"
        ),
        {"c": case_id},
    ).scalar()
    if not image_id:
        return
    for d in ai.get("detections") or []:
        cat = d.get("category")
        if cat not in _ALLOWED:
            cat = "UNKNOWN"
        db.execute(
            text(
                "INSERT INTO detections (image_id, category, confidence, bbox) "
                "VALUES (:i, :c, :f, CAST(:b AS JSONB))"
            ),
            {
                "i": image_id,
                "c": cat,
                "f": float(d.get("confidence", 0.0)),
                "b": json.dumps(d.get("bbox")),
            },
        )

