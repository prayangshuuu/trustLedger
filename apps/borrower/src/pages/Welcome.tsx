import { Link } from "react-router-dom";
import { num2 } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { ScoreMeter, bandColor } from "../ui";

export default function Welcome() {
  const s = useAppState();
  return (
    <main className="welcome">
      <div className="welcome-grid site-width">
        <section className="welcome-copy" aria-labelledby="welcome-title">
          <h1 tabIndex={-1} id="welcome-title">
            {s.t("welcome_title")} {s.t("welcome_accent")}
          </h1>
          <p className="welcome-tagline">{s.t("welcome_intro")}</p>
          <div className="welcome-actions">
            <Link className="btn btn-filled btn-hero" data-testid="use_own_data" to={s.hasSession ? "/dashboard" : s.demoEnabled ? "/login" : "/register"}>
              {s.t(s.hasSession ? "my_dashboard" : "get_score")}
            </Link>
            {!s.hasSession && <Link className="btn btn-outlined btn-hero" data-testid="home_sign_in" to="/login">{s.t("sign_in")}</Link>}
          </div>
        </section>

        <section className="example" aria-labelledby="preview-title">
          <h2 id="preview-title">{s.t("score_preview")}</h2>
          <ScoreMeter score={691} label={s.t("band_Good")} color={bandColor("Good")} lang={s.lang} preview />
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
