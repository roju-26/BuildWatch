// Prototype admin access gate (frontend only).
// This hides the Admin screen from normal users. It is NOT real security:
// the password is checked in the browser and the backend does not check it.
const KEY = "buildwatch_admin";

export function isAdmin() {
  try {
    return sessionStorage.getItem(KEY) === "true";
  } catch {
    return false;
  }
}

export function login(password) {
  const expected = import.meta.env.VITE_ADMIN_PASSWORD;
  if (!expected) {
    return {
      ok: false,
      message: "Admin login is not configured on this computer.",
    };
  }
  if (password === expected) {
    try {
      sessionStorage.setItem(KEY, "true");
    } catch {
      // storage unavailable: the user stays logged out
    }
    return { ok: true };
  }
  return { ok: false, message: "Incorrect password." };
}

export function logout() {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    // nothing to remove
  }
}
