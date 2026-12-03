-- BuildWatch database schema v1 (PostgreSQL + PostGIS)
-- Owner: Member 2

CREATE EXTENSION IF NOT EXISTS postgis;

-- Counter used by the backend to generate case IDs like BW-2026-00001
CREATE TABLE IF NOT EXISTS case_counters (
    year INTEGER PRIMARY KEY,
    last_number INTEGER NOT NULL DEFAULT 0
);

-- Main table: one row per obstruction case
CREATE TABLE IF NOT EXISTS cases (
    case_id VARCHAR(20) PRIMARY KEY,
    reporter_role VARCHAR(20) NOT NULL
        CHECK (reporter_role IN ('CITIZEN', 'FIELD_WORKER', 'ADMINISTRATOR')),
    description TEXT,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    location geography(Point, 4326) NOT NULL,
    public_area_type VARCHAR(20) NOT NULL
        CHECK (public_area_type IN ('FOOTPATH', 'ROAD', 'DRAIN')),
    primary_category VARCHAR(20),
    severity INTEGER NOT NULL DEFAULT 1
        CHECK (severity BETWEEN 1 AND 4),
    status VARCHAR(30) NOT NULL DEFAULT 'REPORTED'
        CHECK (status IN ('REPORTED', 'UNDER_REVIEW', 'ASSIGNED', 'IN_PROGRESS',
                          'VERIFICATION_PENDING', 'RESOLVED', 'CLOSED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Fast "find nearby cases" searches (used for duplicate detection)
CREATE INDEX IF NOT EXISTS idx_cases_location ON cases USING GIST (location);

CREATE TABLE IF NOT EXISTS case_images (
    id SERIAL PRIMARY KEY,
    case_id VARCHAR(20) NOT NULL REFERENCES cases(case_id),
    image_type VARCHAR(20) NOT NULL CHECK (image_type IN ('ORIGINAL', 'FOLLOW_UP')),
    file_path TEXT NOT NULL,
    note TEXT DEFAULT '',
    removal_status VARCHAR(20) CHECK (removal_status IN ('REMAINS', 'EXPANDED', 'REMOVED')),
    image_similarity DOUBLE PRECISION,
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS detections (
    id SERIAL PRIMARY KEY,
    image_id INTEGER NOT NULL REFERENCES case_images(id),
    category VARCHAR(20) NOT NULL
        CHECK (category IN ('RUBBLE', 'SAND', 'BRICKS', 'CEMENT_BAGS', 'METAL_RODS', 'UNKNOWN')),
    confidence DOUBLE PRECISION NOT NULL,
    bbox JSONB
);

CREATE TABLE IF NOT EXISTS status_history (
    id SERIAL PRIMARY KEY,
    case_id VARCHAR(20) NOT NULL REFERENCES cases(case_id),
    old_status VARCHAR(30),
    new_status VARCHAR(30) NOT NULL,
    note TEXT DEFAULT '',
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS duplicate_links (
    id SERIAL PRIMARY KEY,
    case_id VARCHAR(20) NOT NULL REFERENCES cases(case_id),
    duplicate_image_path TEXT,
    location_similarity DOUBLE PRECISION,
    image_similarity DOUBLE PRECISION,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS verifications (
    id SERIAL PRIMARY KEY,
    case_id VARCHAR(20) NOT NULL REFERENCES cases(case_id),
    ai_removal_status VARCHAR(20),
    ai_similarity DOUBLE PRECISION,
    verified BOOLEAN NOT NULL,
    note TEXT DEFAULT '',
    verified_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

