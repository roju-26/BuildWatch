import { API_BASE_URL, USE_MOCK } from "../config";
import { mockCases, mockHistory, mockFollowUps } from "../mocks/mockCases";

// Turns a backend image path such as /uploads/abc.png into a full URL.
function absoluteUrl(path) {
  if (!path || typeof path !== "string") return path;
  if (/^(https?:|blob:|data:)/i.test(path)) return path;
  return `${API_BASE_URL}${path.startsWith("/") ? "" : "/"}${path}`;
}

// Makes a case coming from the backend safe for the screens.
function normalizeCase(c) {
  if (!c) return c;
  return {
    ...c,
    image: absoluteUrl(c.image),
    detected_debris: Array.isArray(c.detected_debris)
      ? c.detected_debris.map((d) => (typeof d === "string" ? d : d.category))
      : [],
    follow_ups: Array.isArray(c.follow_ups)
      ? c.follow_ups.map((f) => ({ ...f, image: absoluteUrl(f.image) }))
      : [],
  };
}

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, options);
  } catch {
    throw new Error(
      `Cannot reach the backend at ${API_BASE_URL}. Is it running? (If it is, this may be a CORS problem.)`,
    );
  }
  if (!res.ok) {
    let detail = "";
    try {
      const body = await res.json();
      detail =
        typeof body.detail === "string"
          ? body.detail
          : JSON.stringify(body.detail ?? body);
    } catch {
      // the response had no JSON body
    }
    throw new Error(`API error ${res.status}${detail ? `: ${detail}` : ""}`);
  }
  return res.json();
}

function sendJson(path, method, body) {
  return request(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

// Mock helper: changes a case in memory and adds a history entry.
// Only used in demo mode. Resets when you refresh the page.
function mockChangeStatus(caseId, status, note) {
  const found = mockCases.find((c) => c.case_id === caseId);
  if (!found) throw new Error("Case not found");
  const now = new Date().toISOString();
  found.status = status;
  found.updated_at = now;
  if (!mockHistory[caseId]) mockHistory[caseId] = [];
  mockHistory[caseId].push({ status, changed_at: now, note });
  return found;
}

// GET /reports
export async function getReports() {
  if (USE_MOCK) return [...mockCases];
  const data = await request("/reports");
  return Array.isArray(data) ? data.map(normalizeCase) : data;
}

// GET /reports/{case_id}
export async function getReport(caseId) {
  if (USE_MOCK) {
    const found = mockCases.find((c) => c.case_id === caseId);
    return found
      ? { ...found, follow_ups: mockFollowUps[caseId] || [] }
      : undefined;
  }
  return normalizeCase(await request(`/reports/${caseId}`));
}

// POST /reports  (FormData: image, description, latitude, longitude, public_area_type, reporter_role)
// The backend links a report within 30 m of an open case to that case and returns the
// existing case. linked_to_existing tells the form when that happened.
export async function createReport(formData) {
  if (USE_MOCK) {
    // MOCK ONLY: this stands in for the backend. In the real system, only the
    // backend generates case IDs, severity and detected debris.
    const now = new Date().toISOString();
    const newCase = {
      case_id: `BW-2026-${String(mockCases.length + 1).padStart(5, "0")}`,
      reporter_role: formData.get("reporter_role"),
      description: formData.get("description"),
      latitude: parseFloat(formData.get("latitude")),
      longitude: parseFloat(formData.get("longitude")),
      public_area_type: formData.get("public_area_type"),
      image: URL.createObjectURL(formData.get("image")),
      detected_debris: [],
      severity: 1,
      status: "REPORTED",
      created_at: now,
      updated_at: now,
    };
    mockCases.push(newCase);
    mockHistory[newCase.case_id] = [
      { status: "REPORTED", changed_at: now, note: "Report submitted" },
    ];
    return newCase;
  }

  let knownIds = new Set();
  try {
    const existing = await getReports();
    knownIds = new Set(existing.map((c) => c.case_id));
  } catch {
    // if this fails we simply cannot tell, and the form shows the normal message
  }

  const created = normalizeCase(
    await request("/reports", { method: "POST", body: formData }),
  );
  return { ...created, linked_to_existing: knownIds.has(created.case_id) };
}

// GET /reports/{case_id}/history
export async function getReportHistory(caseId) {
  if (USE_MOCK) return mockHistory[caseId] || [];
  return request(`/reports/${caseId}/history`);
}

// PUT /reports/{case_id}/status
export async function updateReportStatus(caseId, status, note = "") {
  if (USE_MOCK) return mockChangeStatus(caseId, status, note);
  return sendJson(`/reports/${caseId}/status`, "PUT", { status, note });
}

// POST /reports/{case_id}/verify
export async function verifyReport(caseId, verified = true, note = "") {
  if (USE_MOCK) {
    return mockChangeStatus(
      caseId,
      "RESOLVED",
      note || "Verified by administrator",
    );
  }
  return sendJson(`/reports/${caseId}/verify`, "POST", { verified, note });
}

// GET /dashboard/hotspots
export async function getHotspots() {
  if (USE_MOCK) {
    return mockCases.map((c) => ({
      latitude: c.latitude,
      longitude: c.longitude,
      case_count: 1,
      max_severity: c.severity,
    }));
  }
  return request("/dashboard/hotspots");
}

// POST /reports/{case_id}/follow-up   (FormData: image, note)
export async function submitFollowUp(caseId, formData) {
  if (USE_MOCK) {
    const file = formData.get("image");
    const followUp = {
      image: URL.createObjectURL(file),
      created_at: new Date().toISOString(),
      note: formData.get("note") || "",
      // Fixed demo values only. These are NOT real AI results.
      removal_status: "REMAINS",
      image_similarity: 0.82,
    };
    if (!mockFollowUps[caseId]) mockFollowUps[caseId] = [];
    mockFollowUps[caseId].push(followUp);
    return followUp;
  }
  return request(`/reports/${caseId}/follow-up`, {
    method: "POST",
    body: formData,
  });
}

// GET /reports/{case_id}/evidence-report
// The backend returns the PDF. The frontend only downloads it.
export async function downloadEvidenceReport(caseId) {
  if (USE_MOCK) {
    throw new Error(
      "Evidence reports are generated by the backend (ReportLab). Not available in demo mode.",
    );
  }

  let res;
  try {
    res = await fetch(`${API_BASE_URL}/reports/${caseId}/evidence-report`);
  } catch {
    throw new Error(`Cannot reach the backend at ${API_BASE_URL}.`);
  }
  if (!res.ok) {
    throw new Error(`Could not download the report (error ${res.status})`);
  }

  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${caseId}-evidence-report.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
