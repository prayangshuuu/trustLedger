import { FormEvent, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ApiException, Profile } from "../lib/api";
import { personaName } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon } from "../ui";

const divisions = ["Barishal", "Chattogram", "Dhaka", "Khulna", "Mymensingh", "Rajshahi", "Rangpur", "Sylhet"];
const demoPersonas = ["moon", "student", "homemaker", "newcomer"];
export const initialProfile: Profile = { gender: "", region: "", division: "" };

export function ProfileFields({ profile, onChange }: { profile: Profile; onChange: (profile: Profile) => void }) {
  const s = useAppState();
  return (
    <div className="profile-fields">
      {([
        ["gender", [["F", s.t("woman")], ["M", s.t("man")]]],
        ["region", [["urban", s.t("urban")], ["rural", s.t("rural")]]],
        ["division", divisions.map((division) => [division, s.t(division)])],
      ] as const).map(([field, options]) => (
        <label className="field" key={field}>
          {s.t(field)}
          <select className="input" required value={profile[field]} onChange={(event) => onChange({ ...profile, [field]: event.target.value })}>
            <option value="">{s.t("select_one")}</option>
            {options.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
      ))}
    </div>
  );
}

export default function Account({ mode }: { mode: "register" | "login" }) {
  const s = useAppState();
  const navigate = useNavigate();
  const [profile, setProfile] = useState(initialProfile);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const register = mode === "register";

  if (s.hasSession) return <Navigate to="/dashboard" replace />;
  if (s.demoEnabled) return <Navigate to="/" replace />;

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values = { username: String(form.get("username")), password: String(form.get("password")) };
    setError("");
    setBusy(true);
    try {
      await s.enterAccount(mode, register ? { ...values, ...profile } : values);
      navigate("/dashboard", { replace: true });
    } catch (e) {
      const code = e instanceof ApiException ? e.status : null;
      setError(s.t(code === 401 ? "login_invalid" : code === 409 ? "username_taken" : "err_generic"));
    } finally {
      setBusy(false);
    }
  };

  const demoLogin = async (persona: string) => {
    setError("");
    setBusy(true);
    try {
      await s.enterDemo(persona);
      navigate("/dashboard", { replace: true });
    } catch {
      setError(s.t("err_generic"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="account-page site-width">
      <h1 tabIndex={-1}>{s.t(register ? "create_account" : "sign_in")}</h1>
      <p className="muted">{s.t(register ? "register_intro" : "login_intro")}</p>
      <form className="source-panel" onSubmit={submit} key={mode}>
        <label className="field">{s.t("username")}
          <input className="input" name="username" autoComplete="username" required minLength={3} maxLength={80} pattern="[A-Za-z0-9][A-Za-z0-9_.@+\x2d]{2,79}" />
        </label>
        <label className="field">{s.t("password")}
          <input className="input" type="password" name="password" autoComplete={register ? "new-password" : "current-password"} required minLength={register ? 12 : 1} maxLength={128} />
          {register && <span className="muted">{s.t("password_hint")}</span>}
        </label>
        {register && <ProfileFields profile={profile} onChange={setProfile} />}
        {error && <p role="alert" className="notice notice-warn">{error}</p>}
        <button className="btn btn-filled" disabled={busy}>{s.t(register ? "create_account" : "sign_in")}</button>
      </form>
      <Link to={register ? "/login" : "/register"}>{s.t(register ? "sign_in" : "create_account")}</Link>
      {!register && s.demoLogins && (
        <section aria-labelledby="demo-logins-title">
          <h2 id="demo-logins-title">{s.t("demo_logins_title")}</h2>
          <p className="muted">{s.t("demo_logins_intro")}</p>
          <ul className="persona-list">
            {demoPersonas.map((key) => (
              <li key={key}>
                <button type="button" className="persona-button" data-testid={`demo_login_${key}`} disabled={busy} onClick={() => demoLogin(key)}>
                  <span className="tile-text"><strong className="tile-title">{personaName(key, s.lang)}</strong></span>
                  <Icon name="arrow_forward" size={17} />
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}
