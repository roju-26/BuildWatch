import os
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table

from app.config import settings

SEVERITY_NAMES = {1: "LOW", 2: "MEDIUM", 3: "HIGH", 4: "CRITICAL"}


def _image(path, width_cm=8):
    """Returns an Image for a saved upload, or None if the file is missing."""
    try:
        full = os.path.join(settings.IMAGE_UPLOAD_PATH, os.path.basename(path))
        if os.path.exists(full):
            return Image(full, width=width_cm * cm, height=width_cm * 0.75 * cm)
    except Exception:
        pass
    return None


def build_pdf(case, history, verification):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=f"Evidence report {case['case_id']}")
    st = getSampleStyleSheet()
    p = lambda t, s="BodyText": Paragraph(escape(str(t)), st[s])
    items = [p(f"BuildWatch Evidence Report: {case['case_id']}", "Title")]
    items.append(p("Educational prototype. Final decisions rest with authorised officials.", "Italic"))
    items.append(Spacer(1, 0.4 * cm))

    sev = case["severity"]
    rows = [
        ["Case ID", case["case_id"]],
        ["Reported by", case["reporter_role"]],
        ["Description", case.get("description") or "-"],
        ["Location", f"{case['latitude']}, {case['longitude']}"],
        ["Public area", case["public_area_type"]],
        ["Severity", f"{sev} ({SEVERITY_NAMES.get(sev, '')})"],
        ["Status", case["status"]],
        ["Created", str(case["created_at"])[:19]],
    ]
    items.append(Table([[p(a, "BodyText"), p(b)] for a, b in rows], colWidths=[4 * cm, 12 * cm]))
    items.append(Spacer(1, 0.5 * cm))

    items.append(p("Original photo", "Heading2"))
    img = _image(case.get("image", ""))
    items.append(img if img else p("Image file not available."))

    items.append(p("Follow-up evidence", "Heading2"))
    if not case.get("follow_ups"):
        items.append(p("No follow-up photos."))
    for f in case.get("follow_ups", []):
        items.append(p(f"{str(f['created_at'])[:19]} | AI suggestion: {f['removal_status']} | similarity {f['image_similarity']} | {f['note']}"))
        fi = _image(f["image"])
        if fi:
            items.append(fi)

    items.append(p("Status history", "Heading2"))
    for h in history:
        items.append(p(f"{str(h['changed_at'])[:19]}  {h['status']}  {h['note']}"))

    items.append(p("Administrator verification", "Heading2"))
    if verification:
        decision = "Verified (resolved)" if verification["verified"] else "Not verified"
        items.append(p(f"Decision: {decision}"))
        items.append(p(f"AI suggestion: {verification['ai_removal_status']} (similarity {verification['ai_similarity']})"))
        items.append(p(f"Note: {verification['note']}"))
    else:
        items.append(p("Not verified yet."))

    doc.build(items)
    return buf.getvalue()

