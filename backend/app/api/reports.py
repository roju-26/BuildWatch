import os
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.enums import CaseStatus, PublicAreaType, Role
from app.schemas.case import Case, HistoryItem, StatusUpdate
from app.config import settings
from app.services.analysis import save_detections
from app.services.case_id import generate_case_id
from app.services.duplicates import find_duplicate
from app.services.severity import calculate_severity
from app.services.status_flow import is_allowed
from app.utils.image_storage import save_image

router = APIRouter(prefix="/reports", tags=["reports"])


def _follow_ups(db: Session, case_id: str):
    rows = db.execute(
        text(
            "SELECT file_path, uploaded_at, note, removal_status, image_similarity "
            "FROM case_images WHERE case_id = :c AND image_type = 'FOLLOW_UP' ORDER BY id"
        ),
        {"c": case_id},
    ).mappings().all()
    return [
        {
            "image": r["file_path"],
            "created_at": r["uploaded_at"],
            "note": r["note"] or "",
            "removal_status": r["removal_status"] or "REMAINS",
            "image_similarity": r["image_similarity"] or 0.0,
        }
        for r in rows
    ]


def _debris(db: Session, case_id: str):
    rows = db.execute(
        text(
            "SELECT d.category, d.confidence FROM detections d "
            "JOIN case_images i ON i.id = d.image_id "
            "WHERE i.case_id = :c AND i.image_type = 'ORIGINAL'"
        ),
        {"c": case_id},
    ).mappings().all()
    return [{"category": r["category"], "confidence": r["confidence"]} for r in rows]


def _build_case(db: Session, row) -> dict:
    case = dict(row)
    image = db.execute(
        text(
            "SELECT file_path FROM case_images "
            "WHERE case_id = :c AND image_type = 'ORIGINAL' ORDER BY id LIMIT 1"
        ),
        {"c": case["case_id"]},
    ).scalar()
    case["image"] = image or ""
    case["detected_debris"] = _debris(db, case["case_id"])
    case["follow_ups"] = _follow_ups(db, case["case_id"])
    return case


_CASE_COLUMNS = (
    "case_id, reporter_role, description, latitude, longitude, "
    "public_area_type, severity, status, created_at, updated_at"
)


@router.get("", response_model=List[Case])
def list_reports(db: Session = Depends(get_db)):
    rows = db.execute(
        text(f"SELECT {_CASE_COLUMNS} FROM cases ORDER BY created_at DESC")
    ).mappings().all()
    return [_build_case(db, r) for r in rows]


@router.get("/{case_id}", response_model=Case)
def get_report(case_id: str, db: Session = Depends(get_db)):
    row = db.execute(
        text(f"SELECT {_CASE_COLUMNS} FROM cases WHERE case_id = :c"),
        {"c": case_id},
    ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Case not found")
    return _build_case(db, row)


@router.get("/{case_id}/history", response_model=List[HistoryItem])
def get_history(case_id: str, db: Session = Depends(get_db)):
    exists = db.execute(
        text("SELECT 1 FROM cases WHERE case_id = :c"), {"c": case_id}
    ).scalar()
    if not exists:
        raise HTTPException(status_code=404, detail="Case not found")
    rows = db.execute(
        text(
            "SELECT new_status AS status, changed_at, note "
            "FROM status_history WHERE case_id = :c ORDER BY id"
        ),
        {"c": case_id},
    ).mappings().all()
    return [{"status": r["status"], "changed_at": r["changed_at"], "note": r["note"] or ""} for r in rows]


@router.post("", response_model=Case, status_code=201)
def create_report(
    image: UploadFile = File(...),
    description: str = Form(""),
    latitude: float = Form(...),
    longitude: float = Form(...),
    public_area_type: PublicAreaType = Form(...),
    reporter_role: Role = Form(...),
    db: Session = Depends(get_db),
):
    filename = save_image(image)
    dup = find_duplicate(db, latitude, longitude)
    if dup:
        db.execute(
            text(
                "INSERT INTO duplicate_links (case_id, duplicate_image_path, "
                "location_similarity, image_similarity) VALUES (:c, :p, :ls, 0.0)"
            ),
            {
                "c": dup["matched_case_id"],
                "p": f"/uploads/{filename}",
                "ls": dup["location_similarity"],
            },
        )
        db.commit()
        return get_report(dup["matched_case_id"], db)
    ai = ai_client.analyze(os.path.join(settings.IMAGE_UPLOAD_PATH, filename))
    case_id = generate_case_id(db)
    db.execute(
        text(
            "INSERT INTO cases (case_id, reporter_role, description, latitude, longitude, "
            "location, public_area_type, severity, status) VALUES "
            "(:id, :role, :desc, :lat, :lng, "
            "ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography, :area, :sev, 'REPORTED')"
        ),
        {
            "id": case_id,
            "role": reporter_role.value,
            "desc": description,
            "lat": latitude,
            "lng": longitude,
            "area": public_area_type.value, "sev": calculate_severity(ai.get("primary_category"), public_area_type.value),
        },
    )
    db.execute(
        text(
            "INSERT INTO case_images (case_id, image_type, file_path) "
            "VALUES (:c, 'ORIGINAL', :p)"
        ),
        {"c": case_id, "p": f"/uploads/{filename}"},
    )
    db.execute(
        text(
            "INSERT INTO status_history (case_id, old_status, new_status, note) "
            "VALUES (:c, NULL, 'REPORTED', 'Report submitted')"
        ),
        {"c": case_id},
    )
    save_detections(db, case_id, ai)
    db.commit()
    return get_report(case_id, db)


@router.put("/{case_id}/status", response_model=Case)
def update_status(case_id: str, body: StatusUpdate, db: Session = Depends(get_db)):
    current_value = db.execute(
        text("SELECT status FROM cases WHERE case_id = :c"), {"c": case_id}
    ).scalar()
    if not current_value:
        raise HTTPException(status_code=404, detail="Case not found")
    current = CaseStatus(current_value)
    if not is_allowed(current, body.status):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot change status from {current.value} to {body.status.value}",
        )
    db.execute(
        text("UPDATE cases SET status = :s, updated_at = now() WHERE case_id = :c"),
        {"s": body.status.value, "c": case_id},
    )
    db.execute(
        text(
            "INSERT INTO status_history (case_id, old_status, new_status, note) "
            "VALUES (:c, :o, :n, :note)"
        ),
        {"c": case_id, "o": current.value, "n": body.status.value, "note": body.note},
    )
    db.commit()
    return get_report(case_id, db)




from app.services import ai_client


@router.post("/{case_id}/follow-up")
def submit_follow_up(
    case_id: str,
    image: UploadFile = File(...),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    current_value = db.execute(
        text("SELECT status FROM cases WHERE case_id = :c"), {"c": case_id}
    ).scalar()
    if not current_value:
        raise HTTPException(status_code=404, detail="Case not found")

    original = db.execute(
        text(
            "SELECT file_path FROM case_images "
            "WHERE case_id = :c AND image_type = 'ORIGINAL' ORDER BY id LIMIT 1"
        ),
        {"c": case_id},
    ).scalar()

    filename = save_image(image)
    new_path = f"/uploads/{filename}"

    # AI comparison. Without the AI, similarity is 0.0 and the result is only a suggestion.
    sim = 0.0
    if original:
        sim = ai_client.similarity(
            "uploads/" + original.replace("/uploads/", ""),
            "uploads/" + filename,
        )
    # [DECISION REQUIRED] real REMAINS/EXPANDED/REMOVED logic comes from Member 3's comparison.
    removal_status = "REMAINS"

    db.execute(
        text(
            "INSERT INTO case_images (case_id, image_type, file_path, note, "
            "removal_status, image_similarity) "
            "VALUES (:c, 'FOLLOW_UP', :p, :n, :r, :s)"
        ),
        {"c": case_id, "p": new_path, "n": note, "r": removal_status, "s": sim},
    )

    if current_value == "IN_PROGRESS":
        db.execute(
            text("UPDATE cases SET status = 'VERIFICATION_PENDING', updated_at = now() WHERE case_id = :c"),
            {"c": case_id},
        )
        db.execute(
            text(
                "INSERT INTO status_history (case_id, old_status, new_status, note) "
                "VALUES (:c, 'IN_PROGRESS', 'VERIFICATION_PENDING', 'Follow-up photo submitted')"
            ),
            {"c": case_id},
        )
    db.commit()
    return {
        "image": new_path,
        "created_at": datetime.now(timezone.utc),
        "note": note,
        "removal_status": removal_status,
        "image_similarity": sim,
    }



from app.schemas.case import VerifyRequest


@router.post("/{case_id}/verify", response_model=Case)
def verify_report(case_id: str, body: VerifyRequest, db: Session = Depends(get_db)):
    current_value = db.execute(
        text("SELECT status FROM cases WHERE case_id = :c"), {"c": case_id}
    ).scalar()
    if not current_value:
        raise HTTPException(status_code=404, detail="Case not found")
    if current_value != "VERIFICATION_PENDING":
        raise HTTPException(
            status_code=400,
            detail=f"Case must be VERIFICATION_PENDING to verify (now {current_value})",
        )

    last = db.execute(
        text(
            "SELECT removal_status, image_similarity FROM case_images "
            "WHERE case_id = :c AND image_type = 'FOLLOW_UP' ORDER BY id DESC LIMIT 1"
        ),
        {"c": case_id},
    ).mappings().first()

    new_status = "RESOLVED" if body.verified else "IN_PROGRESS"
    default_note = "Verified by administrator" if body.verified else "Not verified, sent back to work"

    db.execute(
        text(
            "INSERT INTO verifications (case_id, ai_removal_status, ai_similarity, verified, note) "
            "VALUES (:c, :r, :s, :v, :n)"
        ),
        {
            "c": case_id,
            "r": last["removal_status"] if last else None,
            "s": last["image_similarity"] if last else None,
            "v": body.verified,
            "n": body.note,
        },
    )
    db.execute(
        text("UPDATE cases SET status = :s, updated_at = now() WHERE case_id = :c"),
        {"s": new_status, "c": case_id},
    )
    db.execute(
        text(
            "INSERT INTO status_history (case_id, old_status, new_status, note) "
            "VALUES (:c, 'VERIFICATION_PENDING', :n, :note)"
        ),
        {"c": case_id, "n": new_status, "note": body.note or default_note},
    )
    db.commit()
    return get_report(case_id, db)



from fastapi import Response
from app.services.report_pdf import build_pdf


@router.get("/{case_id}/evidence-report")
def evidence_report(case_id: str, db: Session = Depends(get_db)):
    case = get_report(case_id, db)
    history = get_history(case_id, db)
    ver = db.execute(
        text(
            "SELECT ai_removal_status, ai_similarity, verified, note FROM verifications "
            "WHERE case_id = :c ORDER BY id DESC LIMIT 1"
        ),
        {"c": case_id},
    ).mappings().first()
    pdf = build_pdf(case, history, dict(ver) if ver else None)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{case_id}-evidence-report.pdf"'},
    )


