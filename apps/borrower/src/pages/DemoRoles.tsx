import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Json } from "../lib/api";
import { personaName } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, officerDemoUrl, useShowError } from "../ui";

const others = ["student", "homemaker", "newcomer"];

/** One-click entry to both sides of the product: the borrower and the loan officer. */
export default function DemoRoles() {
  const s = useAppState();
  const navigate = useNavigate();
  const showError = useShowError(s);
  const [busy, setBusy] = useState(false);
  const [more, setMore] = useState(false);

  const enter = async (key: string) => {
    setBusy(true);
    try {
      if (s.demoEnabled) {
        const persona = (await s.api.personas()).find((p: Json) => p.key === key);
        if (!persona) throw new Error(`No sample borrower ${key}`);
        await s.selectPersona(persona);
        navigate("/consent");
      } else {
        await s.enterDemo(key);
        navigate("/dashboard");
      }
    } catch (e) {
      showError(e, () => enter(key));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="demo-roles" aria-label={s.t("demo_logins_title")}>
      {!s.demoEnabled && <p className="muted">{s.t("demo_sign_in")}</p>}
      <div className="role-list">
        <button className="role" data-testid="demo_role_borrower" disabled={busy} onClick={() => enter("moon")}>
          <span className="tile-text"><strong>{s.t("demo_borrower")}</strong><span>{s.t("demo_borrower_note")}</span></span>
          <Icon name="arrow_forward" size={20} />
        </button>
        <a className="role" data-testid="demo_role_officer" href={officerDemoUrl}>
          <span className="tile-text"><strong>{s.t("demo_officer")}</strong><span>{s.t("demo_officer_note")}</span></span>
          <Icon name="arrow_forward" size={20} />
        </a>
      </div>
      <button className="text-btn" data-testid="try_demo_switch" aria-expanded={more} aria-controls="demo-profiles" onClick={() => setMore(!more)}>
        {s.t(more ? "hide_demo" : "try_demo")}
      </button>
      <div id="demo-profiles" hidden={!more}>
        <ul className="persona-list" aria-label={s.t("demo_mode")}>
          {others.map((key) => (
            <li key={key}>
              <button className="persona-button" data-testid={`persona_${key}`} disabled={busy} onClick={() => enter(key)}>
                <span className="tile-text"><strong className="tile-title">{personaName(key, s.lang)}</strong></span>
                <Icon name="arrow_forward" size={17} />
              </button>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
