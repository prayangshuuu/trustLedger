import { type FormEvent, type ReactNode, useEffect, useState } from "react";
import { Link, NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { ApiError, api, apiGet, getApiKey, getStaffToken, setApiKey, setStaffToken } from "./api/client";
import Admin from "./pages/Admin";
import Applicant from "./pages/Applicant";
import Distribution from "./pages/Distribution";
import Fairness from "./pages/Fairness";
import Feed from "./pages/Feed";
import MapPage from "./pages/MapPage";
import Overview from "./pages/Overview";
import Reports from "./pages/Reports";

type Theme = "light" | "dark";

function initialTheme(): Theme {
  try {
    const saved = localStorage.getItem("tl_theme");
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    /* ignore */
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function Login({ onLogin }: { onLogin: (key: string) => void }) {
  const [key, setKey] = useState("");
  const [error, setError] = useState<string | null>(null);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await apiGet("/stats/overview", key);
      onLogin(key);
    } catch (err) {
      setError(err instanceof ApiError && err.status === 401 ? "Invalid API key" : "Cannot reach the TrustLedger API");
    }
  };
  return (
    <div className="login">
      <form onSubmit={submit} aria-label="login">
        <div className="brand" style={{ color: "var(--text)", margin: 0 }}>Trust<span>Ledger</span></div>
        <p className="subtitle" style={{ margin: 0 }}>Lender dashboard · sign in with your API key</p>
        <input aria-label="API key" type="password" placeholder="X-API-Key" value={key} onChange={(e) => setKey(e.target.value)} autoFocus />
        {error && <div className="error">{error}</div>}
        <button className="btn" type="submit">Sign in</button>
        <Link to="/admin">Staff sign-in</Link>
      </form>
    </div>
  );
}

const NAV = [
  ["/", "Overview"],
  ["/distribution", "Score distribution"],
  ["/fairness", "Fairness"],
  ["/map", "Division map"],
  ["/feed", "Live feed"],
  ["/reports", "Reports"],
] as const;

export default function App() {
  const { pathname } = useLocation();
  const [theme, setTheme] = useState<Theme>(initialTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("tl_theme", theme);
    } catch {
      /* ignore */
    }
  }, [theme]);

  const themeButton = <button onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>{theme === "dark" ? "Light theme" : "Dark theme"}</button>;
  return pathname === "/admin" || pathname.startsWith("/admin/") ? <Admin themeButton={themeButton} /> : <LenderDashboard themeButton={themeButton} />;
}

function LenderDashboard({ themeButton }: { themeButton: ReactNode }) {
  const [authed, setAuthed] = useState<boolean | null>(null);
  const [decisionAccess, setDecisionAccess] = useState(!getStaffToken());

  useEffect(() => {
    // A stored key, or an API running without keys (local dev), skips the login form
    api.overview().then(() => setAuthed(true), () => setAuthed(false));
    if (getStaffToken()) {
      apiGet<{ permissions: string[] }>("/portal/staff/me").then(
        (staff) => setDecisionAccess(staff.permissions.includes("decisions:read")),
        () => setDecisionAccess(false),
      );
    }
  }, []);

  if (authed === null) return null;
  if (!authed)
    return (
      <Login
        onLogin={(key) => {
          setStaffToken(null);
          setApiKey(key);
          setDecisionAccess(true);
          setAuthed(true);
        }}
      />
    );

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">Trust<span>Ledger</span></div>
        <nav className="nav">
          {NAV.filter(([to]) => to !== "/feed" || decisionAccess).map(([to, label]) => (
            <NavLink key={to} to={to} end={to === "/"}>{label}</NavLink>
          ))}
        </nav>
        <div className="spacer" />
        <Link to="/admin">{getStaffToken() ? "Staff workspace" : "Staff sign-in"}</Link>
        {themeButton}
        {getApiKey() && (
          <button onClick={() => { setApiKey(null); setAuthed(false); }}>Sign out</button>
        )}
      </aside>
      <main>
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/distribution" element={<Distribution />} />
          <Route path="/fairness" element={<Fairness />} />
          <Route path="/map" element={<MapPage />} />
          <Route path="/feed" element={decisionAccess ? <Feed /> : <Navigate to="/" replace />} />
          <Route path="/applicant/:id" element={decisionAccess ? <Applicant /> : <Navigate to="/" replace />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </main>
    </div>
  );
}
