import { ReactNode, useEffect } from "react";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AppState, useAppState } from "./lib/state";
import Account from "./pages/Account";
import Assistant from "./pages/Assistant";
import Dashboard from "./pages/Dashboard";
import Bhorsha from "./pages/Bhorsha";
import Connect from "./pages/Connect";
import Consent from "./pages/Consent";
import Loan from "./pages/Loan";
import Privacy from "./pages/Privacy";
import Processing from "./pages/Processing";
import Reasons from "./pages/Reasons";
import Repay from "./pages/Repay";
import Review from "./pages/Review";
import Score from "./pages/Score";
import Settings from "./pages/Settings";
import Welcome from "./pages/Welcome";
import { SiteHeader, staffUrl } from "./ui";

/** Routes behind the session redirect to / when it is missing; routes that need a decision fall back to /connect. */
export function redirectFor(state: AppState, location: string): string | null {
  if (location === "/") return null;
  if (!state.hasSession) return "/";
  if (["/score", "/reasons", "/loan"].includes(location) && state.decision == null) return "/connect";
  if (location === "/repay" && state.applicationId == null) return "/connect";
  return null;
}

function Guard({ children }: { children: ReactNode }) {
  const s = useAppState();
  const { pathname } = useLocation();
  const target = redirectFor(s, pathname);
  return target ? <Navigate to={target} replace /> : <>{children}</>;
}

const page = (element: ReactNode) => <Guard>{element}</Guard>;

export default function App() {
  const state = useAppState();
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo(0, 0);
    document.querySelector<HTMLElement>("main h1")?.focus({ preventScroll: true });
  }, [pathname]);

  return (
    <>
      <SiteHeader state={state} />
      <Routes>
        <Route path="/" element={page(<Welcome />)} />
        <Route path="/login" element={<Account mode="login" />} />
        <Route path="/register" element={<Account mode="register" />} />
        <Route path="/privacy" element={<Privacy />} />
        <Route path="/dashboard" element={page(<Dashboard />)} />
        <Route path="/consent" element={page(<Consent />)} />
        <Route path="/connect" element={page(<Connect />)} />
        <Route path="/review" element={page(<Review />)} />
        <Route path="/processing" element={page(<Processing />)} />
        <Route path="/score" element={page(<Score />)} />
        <Route path="/reasons" element={page(<Reasons />)} />
        <Route path="/loan" element={page(<Loan />)} />
        <Route path="/repay" element={page(<Repay />)} />
        <Route path="/bhorsha" element={page(<Bhorsha />)} />
        <Route path="/assistant" element={page(<Assistant />)} />
        <Route path="/settings" element={page(<Settings />)} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      {pathname === "/" && (
        <footer className="landing-footer">
          <div className="site-width">
            <div>
              <Link to="/" className="footer-brand" lang="en">TrustLedger</Link>
              <p>{state.t("footer_mission")}</p>
            </div>
            <nav aria-label={state.t("footer_navigation")}>
              <a href="#about">{state.t("about_title")}</a>
              <Link to="/privacy">{state.t("notice_title")}</Link>
              {!state.demoEnabled && <Link to={state.hasSession ? "/dashboard" : "/login"}>{state.t(state.hasSession ? "my_dashboard" : "sign_in")}</Link>}
              <a href={staffUrl}>{state.t("staff_portal")}</a>
            </nav>
          </div>
        </footer>
      )}
    </>
  );
}
