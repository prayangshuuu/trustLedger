import { FormEvent, useEffect, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ApiException, Json, Profile, SignInStep } from "../lib/api";
import { biometricSupported, checkBiometric } from "../lib/biometric";
import { useAppState } from "../lib/state";
import DemoRoles from "./DemoRoles";

const divisions = ["Barishal", "Chattogram", "Dhaka", "Khulna", "Mymensingh", "Rajshahi", "Rangpur", "Sylhet"];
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

const problems: Record<string, string> = {
  username_taken: "username_taken", email_taken: "email_taken", wrong_code: "code_wrong", biometric_failed: "bio_failed",
};
const problemOf = (e: unknown) => {
  if (!(e instanceof ApiException)) return "bio_failed"; // cancelled or refused by the device
  const byStatus: Record<number, string> = { 401: "login_invalid", 410: "step_expired", 429: "try_later", 503: "mail_failed" };
  return problems[e.message] ?? byStatus[e.status ?? 0] ?? e.l10nKey;
};

/** Password, then the code from the email, then a fingerprint or face check. */
export default function Account({ mode }: { mode: "register" | "login" }) {
  const s = useAppState();
  const navigate = useNavigate();
  const [profile, setProfile] = useState(initialProfile);
  const [step, setStep] = useState<SignInStep | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const register = mode === "register";
  useEffect(() => { setStep(null); setError(""); }, [mode]);

  if (s.hasSession) return <Navigate to="/dashboard" replace />;
  if (s.demoEnabled && register) return <Navigate to="/login" replace />;

  const attempt = async (work: () => Promise<void>) => {
    setError("");
    setNote("");
    setBusy(true);
    try {
      await work();
    } catch (e) {
      setError(problemOf(e));
      if (e instanceof ApiException && (e.status === 410 || e.status === 409)) setStep(null);
    } finally {
      setBusy(false);
    }
  };

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = form.get("email");
    const values = {
      username: String(form.get("username")), password: String(form.get("password")),
      ...(email ? { email: String(email) } : {}), ...(register ? profile : {}),
    };
    void attempt(async () => setStep(await s.api.startSignIn(mode, values, s.lang)));
  };
  const submitCode = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const code = String(new FormData(event.currentTarget).get("code"));
    void attempt(async () => setStep({ ...step!, ...await s.api.checkCode(step!.ticket!, code) }));
  };
  const resend = () => attempt(async () => {
    await s.api.resendCode(step!.ticket!);
    setNote("code_resent");
  });
  const finish = () => attempt(async () => {
    const credential = await checkBiometric(step as { web_create: Json; web_get?: Json });
    await s.finishSignIn(step!.ticket!, credential);
    navigate("/dashboard", { replace: true });
  });

  const problem = error && <p role="alert" className="notice notice-warn">{s.t(error)}</p>;
  const restart = <button type="button" className="text-btn" disabled={busy} onClick={() => { setStep(null); setError(""); }}>{s.t("start_again")}</button>;

  if (step?.step === "code") return (
    <main className="account-page site-width">
      <h1 tabIndex={-1}>{s.t("code_title")}</h1>
      <p className="muted">{s.t("code_sent").replace("{email}", step.email ?? "")}</p>
      <form className="source-panel" onSubmit={submitCode}>
        <label className="field">{s.t("code")}
          <input className="input code-input" name="code" data-testid="code" autoFocus autoComplete="one-time-code" inputMode="numeric" pattern="[0-9]{6}" maxLength={6} required />
        </label>
        {problem}
        {note && <p role="status" className="muted">{s.t(note)}</p>}
        <button className="btn btn-filled" disabled={busy}>{s.t("continue")}</button>
      </form>
      <div className="wrap">
        <button type="button" className="text-btn" disabled={busy} onClick={() => void resend()}>{s.t("code_resend")}</button>
        {restart}
      </div>
    </main>
  );

  if (step?.step === "biometric") return (
    <main className="account-page site-width">
      <h1 tabIndex={-1}>{s.t("bio_title")}</h1>
      <p className="muted">{s.t("bio_note")}</p>
      <section className="source-panel">
        {biometricSupported() ? problem : <p role="alert" className="notice notice-warn">{s.t("bio_missing")}</p>}
        <button className="btn btn-filled" data-testid="biometric" disabled={busy || !biometricSupported()} onClick={() => void finish()}>{s.t("bio_button")}</button>
      </section>
      <div className="wrap">{restart}</div>
    </main>
  );

  const askEmail = register || step?.step === "email";
  return (
    <main className="account-page site-width">
      <h1 tabIndex={-1}>{s.t(register ? "create_account" : "sign_in")}</h1>
      <p className="muted">{s.t(s.demoEnabled ? "demo_roles_intro" : register ? "register_intro" : "login_intro")}</p>
      {!s.demoEnabled && <><form className="source-panel" onSubmit={submit} key={mode}>
        <label className="field">{s.t("username")}
          <input className="input" name="username" autoComplete="username" required minLength={3} maxLength={80} pattern="[A-Za-z0-9][A-Za-z0-9_.@+\x2d]{2,79}" />
        </label>
        <label className="field">{s.t("password")}
          <input className="input" type="password" name="password" autoComplete={register ? "new-password" : "current-password"} required minLength={register ? 12 : 1} maxLength={128} />
          {register && <span className="muted">{s.t("password_hint")}</span>}
        </label>
        {askEmail && <label className="field">{s.t("email")}
          <input className="input" type="email" name="email" autoComplete="email" required maxLength={254} autoFocus={!register} />
          <span className="muted">{s.t(register ? "email_hint" : "email_add")}</span>
        </label>}
        {register && <ProfileFields profile={profile} onChange={setProfile} />}
        {register && <p className="muted">{s.hostedAbroad && `${s.t("notice_abroad")} `}<Link to="/privacy">{s.t("notice_read")}</Link></p>}
        {problem}
        <button className="btn btn-filled" disabled={busy}>{s.t(register ? "create_account" : "sign_in")}</button>
      </form>
      <Link className="account-switch" to={register ? "/login" : "/register"}>{s.t(register ? "sign_in" : "create_account")}</Link></>}
      {(s.demoEnabled || (s.demoLogins && !register)) && <DemoRoles />}
    </main>
  );
}
