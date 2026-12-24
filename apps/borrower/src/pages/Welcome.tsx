import { Link } from "react-router-dom";
import { num2 } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, ScoreMeter, bandColor } from "../ui";
import DemoRoles from "./DemoRoles";

export default function Welcome() {
  const s = useAppState();
  return (
    <main className="welcome">
      <div className="welcome-grid site-width">
        <section className="welcome-copy" aria-labelledby="welcome-title">
          <h1 tabIndex={-1} id="welcome-title">
            {s.t("welcome_title")} <span>{s.t("welcome_accent")}</span>
          </h1>
          <p className="welcome-tagline">{s.t("welcome_intro")}</p>
          {!s.demoEnabled && <div className="welcome-actions">
            <Link className="btn btn-filled btn-hero" data-testid="use_own_data" to={s.hasSession ? "/dashboard" : "/register"}>
              {s.t(s.hasSession ? "my_dashboard" : "use_own_data")} <Icon name="arrow_forward" size={19} />
            </Link>
          </div>}
          {(s.demoEnabled || (s.demoLogins && !s.hasSession)) && <DemoRoles />}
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
