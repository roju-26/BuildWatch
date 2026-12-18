import { useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Navigate,
} from "react-router-dom";
import Home from "./pages/Home";
import ReportForm from "./pages/ReportForm";
import CaseList from "./pages/CaseList";
import CaseDetails from "./pages/CaseDetails";
import AdminDashboard from "./pages/AdminDashboard";
import AdminLogin from "./pages/AdminLogin";
import Hotspots from "./pages/Hotspots";
import DemoBanner from "./components/DemoBanner";
import { isAdmin, logout } from "./auth";

function Page({ children, wide }) {
  return (
    <div className={wide ? "container container-wide" : "container"}>
      {children}
    </div>
  );
}

function App() {
  const [admin, setAdmin] = useState(isAdmin());

  function handleLogout() {
    logout();
    setAdmin(false);
  }

  return (
    <BrowserRouter>
      <DemoBanner />
      <nav className="navbar">
        <NavLink to="/" className="brand">
          🏗️ BuildWatch
        </NavLink>
        <div className="nav-links">
          <NavLink to="/" end>
            Home
          </NavLink>
          <NavLink to="/report">Report</NavLink>
          <NavLink to="/cases">Cases</NavLink>
          <NavLink to="/hotspots">Hotspots</NavLink>
          <NavLink to="/admin">Admin</NavLink>
          {admin && (
            <button type="button" className="nav-logout" onClick={handleLogout}>
              Logout
            </button>
          )}
        </div>
      </nav>

      <Routes>
        <Route path="/" element={<Home />} />
        <Route
          path="/report"
          element={
            <Page>
              <ReportForm />
            </Page>
          }
        />
        <Route
          path="/cases"
          element={
            <Page>
              <CaseList />
            </Page>
          }
        />
        <Route
          path="/cases/:caseId"
          element={
            <Page>
              <CaseDetails />
            </Page>
          }
        />
        <Route
          path="/hotspots"
          element={
            <Page wide>
              <Hotspots />
            </Page>
          }
        />
        <Route
          path="/admin/login"
          element={
            admin ? (
              <Navigate to="/admin" replace />
            ) : (
              <Page>
                <AdminLogin onLogin={() => setAdmin(true)} />
              </Page>
            )
          }
        />
        <Route
          path="/admin"
          element={
            admin ? (
              <Page wide>
                <AdminDashboard />
              </Page>
            ) : (
              <Navigate to="/admin/login" replace />
            )
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
