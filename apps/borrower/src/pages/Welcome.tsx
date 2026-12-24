import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Json } from "../lib/api";
import { num2, personaName } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, ScoreMeter, Spinner, bandColor, useShowError } from "../ui";

export default function Welcome() {
  const s = useAppState();
  const navigate = useNavigate();
  const showError = useShowError(s);
  const [personas, setPersonas] = useState<Json[] | null>(null);
  const [personaErr, setPersonaErr] = useState(false);
  const [busy, setBusy] = useState(false);
  const [showDemo, setShowDemo] = useState(false);

  const loadPersonas = () => {
    setPersonaErr(false);
    setPersonas(null);
    s.api.personas().then(setPersonas, () => setPersonaErr(true));
  };

  const pick = async (p: Json) => {
    setBusy(true);
    try {
      await s.selectPersona(p);
      navigate("/consent");
    } catch (e) {
      showError(e, () => pick(p));
    } finally {
      setBusy(false);
    }
  };

  const toggleDemo = () => {
    setShowDemo(!showDemo);
    if (!showDemo && !personas) loadPersonas();
  };

  return (
    <main className="welcome">
      <div className="welcome-grid site-width">
        <section className="welcome-copy" aria-labelledby="welcome-title">
          <h1 tabIndex={-1} id="welcome-title">
            {s.t("welcome_title")} <span>{s.t("welcome_accent")}</span>
          </h1>
          <p className="welcome-tagline">{s.t("welcome_intro")}</p>
          <div className="welcome-actions">
            {!s.demoEnabled && <Link className="btn btn-filled btn-hero" data-testid="use_own_data" to={s.hasSession ? "/dashboard" : "/register"}>
              {s.t(s.hasSession ? "my_dashboard" : "use_own_data")} <Icon name="arrow_forward" size={19} />
            </Link>}
            {s.demoEnabled && <button
              className="btn btn-filled"
              data-testid="try_demo_switch"
              aria-expanded={showDemo}
              aria-controls="demo-profiles"
              disabled={busy}
              onClick={toggleDemo}
            >
              {s.t(showDemo ? "hide_demo" : "try_demo")}
            </button>}
          </div>
          <div className="personas" id="demo-profiles" hidden={!showDemo}>
            {showDemo && (
              <>
                <h2>{s.t("demo_mode")}</h2>
                {personaErr ? (
                  <div role="alert" className="notice notice-warn">
                    <p>{s.t("err_network")}</p>
                    <button className="text-btn" onClick={loadPersonas}>{s.t("retry")}</button>
                  </div>
                ) : personas == null ? (
                  <p className="inline-status" role="status"><Spinner size={18} />{s.t("loading")}</p>
                ) : personas.length === 0 ? (
                  <p className="muted">{s.t("no_personas")}</p>
                ) : (
                  <ul className="persona-list">
                    {personas.map((p) => (
                      <li key={p.key}>
                        <button className="persona-button" data-testid={`persona_${p.key}`} disabled={busy} onClick={() => pick(p)}>
                          <span className="source-icon"><Icon name={p.key === "newcomer" ? "sms" : "wallet"} size={18} /></span>
                          <span className="tile-text">
                            <strong className="tile-title">{personaName(p.key, s.lang)}</strong>
                            <span className="tile-subtitle" lang="en">{p.description}</span>
                          </span>
                          <Icon name="arrow_forward" size={17} />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </>
            )}
          </div>
          <p className="welcome-privacy"><Icon name="shield" size={17} />{s.t("privacy_label")}</p>
        </section>

        <section className="preview-board" aria-labelledby="preview-title">
          <div className="preview-card">
            <div className="preview-heading">
              <span className="source-icon"><Icon name="chart" size={19} /></span>
              <h2 id="preview-title">{s.t("score_preview")}</h2>
            </div>
            <ScoreMeter score={691} label={s.t("band_Good")} color={bandColor("Good")} lang={s.lang} preview />
          </div>
          <div className="preview-inputs">
            <h3>{s.t("score_factors")}</h3>
            <div className="preview-sources">
              <span><Icon name="wallet" size={18} />{s.t("wallet_activity")}</span>
              <span><Icon name="receipt" size={18} />{s.t("src_bills")}</span>
            </div>
          </div>
        </section>
      </div>

      <section className="how-it-works" id="how-it-works" aria-labelledby="how-title">
        <div className="how-inner site-width">
          <h2 id="how-title">{s.t("how_it_works")}</h2>
          <ol>
            {(["choose_sources", "connect_short", "understand_score"] as const).map((step, index) => (
              <li key={step}>
                <span className="how-number" aria-hidden="true">{num2(index + 1, s.lang)}</span>
                <div>
                  <h3>{s.t(step)}</h3>
                  <p>{s.t(`${step}_detail`)}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
      </section>
      <section className="landing-about site-width" id="about" aria-labelledby="about-title">
        <div>
          <h2 id="about-title">{s.t("about_title")}</h2>
          <p className="about-lead">{s.t("about_lead")}</p>
        </div>
        <div className="about-copy">
          <p>{s.t("about_mission")}</p>
          <div id="privacy">
            <h3>{s.t("privacy_label")}</h3>
            <p>{s.t("about_privacy")}</p>
          </div>
        </div>
      </section>
    </main>
  );
}
