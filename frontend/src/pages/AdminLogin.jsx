import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { login } from "../auth";
import "./AdminLogin.css";

export default function AdminLogin({ onLogin }) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  function handleSubmit(e) {
    e.preventDefault();
    const result = login(password);
    if (!result.ok) {
      setError(result.message);
      return;
    }
    onLogin();
    navigate("/admin");
  }

  return (
    <form className="card login-card" onSubmit={handleSubmit}>
      <h2>🔐 Administrator login</h2>
      <p className="sub-text">
        Only administrators can assign, verify and close cases.
      </p>

      <div className="field">
        <label>Password</label>
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
          placeholder="Enter the administrator password"
        />
      </div>

      {error && <div className="alert-error">{error}</div>}

      <button type="submit" className="btn btn-primary">
        Log in
      </button>

      <p className="login-note">
        Prototype access gate. Final decisions remain with authorised officials.
      </p>
    </form>
  );
}
