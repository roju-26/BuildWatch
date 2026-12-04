# BuildWatch Database Schema (PostgreSQL + PostGIS, hosted on Neon)

Owner: Member 2. The full SQL is in database/schema.sql.

| Table | What it stores |
|---|---|
| cases | One row per obstruction case: ID, reporter role, description, location (PostGIS geography), area type, main category, severity, status, timestamps |
| case_counters | The last used number for each year, so case IDs like BW-2026-00001 never repeat |
| case_images | Every photo of a case: the ORIGINAL report photo and FOLLOW_UP photos, with the AI removal_status and image_similarity for follow-ups |
| detections | Debris found by the AI in an image: category, confidence and bounding box |
| status_history | Every status change of a case, with the old status, new status, note and time |
| duplicate_links | Reports that matched an existing open case (within 30 m), with location and image similarity |
| verifications | The administrator's final decision on a case, next to the AI suggestion it was based on |

Notes:
- The backend is the only code that reads or writes the database.
- Severity is calculated only in backend/app/services/severity.py.
- The AI result is a suggestion. The administrator makes the final decision.
