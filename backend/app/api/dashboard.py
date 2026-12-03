from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.case import Hotspot

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/hotspots", response_model=List[Hotspot])
def get_hotspots(db: Session = Depends(get_db)):
    rows = db.execute(
        text(
            "SELECT ROUND(latitude::numeric, 3) AS latitude, "
            "ROUND(longitude::numeric, 3) AS longitude, "
            "COUNT(*) AS case_count, MAX(severity) AS max_severity "
            "FROM cases GROUP BY 1, 2"
        )
    ).mappings().all()
    return [
        {
            "latitude": float(r["latitude"]),
            "longitude": float(r["longitude"]),
            "case_count": int(r["case_count"]),
            "max_severity": int(r["max_severity"]),
        }
        for r in rows
    ]

