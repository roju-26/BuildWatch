// The only place for the API address, the mock switch and the default map centre.
// "/api" goes through the Vite dev proxy (see vite.config.js) to the FastAPI backend.
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api";

// true = use demo data in the browser, false = call the real FastAPI backend
export const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";

// Default map centre [latitude, longitude]. Change it here only.
export const DEFAULT_MAP_CENTER = [12.9716, 77.5946];
