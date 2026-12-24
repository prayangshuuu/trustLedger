import { Link, useNavigate } from "react-router-dom";
import { Json } from "../lib/api";
import { Lang, num2 } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, SectionHeader, TLScaffold } from "../ui";

function ReasonRow({ reason, good, lang }: { reason: Json; good: boolean; lang: Lang }) {
  return (
    <li className="tile" data-testid={`reason_${reason.feature}`}>
      <Icon
        name={good ? "check_circle" : "warning"}
        size={21}
        color={good ? "var(--good)" : "var(--warn)"}
      />
      <div className="tile-text">
        <div lang={lang === "bn" ? "bn" : "en"} className="tile-title semibold">{lang === "bn" ? reason.text : reason.label}</div>
        <div lang={lang === "bn" ? "en" : "bn"} className="tile-subtitle">{lang === "bn" ? reason.label : reason.text}</div>
      </div>
    </li>
  );
}

export default function Reasons() {
  const s = useAppState();
  const navigate = useNavigate();
  const result = s.result;
  const d = s.decision;
  if (result == null || d == null) return null;
  const reasons = (d.reasons ?? []) as Json[];
  const good = reasons.filter((r) => r.kind === "good");
  const bad = reasons.filter((r) => r.kind === "bad");
  const tips = (result.grounded_tips ?? []) as Json[];
  const status = result.status as string;
  const demo = s.demoEnabled && s.personaKey !== "real_user";
  const dq = result.data_quality ?? d.data_quality ?? s.lastDataQuality;

  return (
    <TLScaffold
      state={s}
      title={s.t("why")}
      bottom={
        status === "approved" ? (
          <button className="btn btn-filled" data-testid="see_offer" onClick={() => navigate("/loan")}>{s.t(demo ? "see_offer" : "view_assessment")}</button>
        ) : (
          <button className="btn btn-outlined block" onClick={() => navigate("/")}>{s.t("home")}</button>
        )
      }
    >
      {result.summary_bn != null && <p className="notice summary" lang="bn">{result.summary_bn}</p>}
      {s.aiAvailable && <Link className="btn btn-outlined" data-testid="ask_ai" to="/assistant"><Icon name="sms" size={18} /> {s.t("assistant_ask_score")}</Link>}
      <div className="factor-grid">
        {([{ key: "helped", rows: good }, { key: "improve", rows: bad }] as const).map(({ key, rows }) => rows.length > 0 && (
          <section className="source-panel" key={key}>
            <SectionHeader>{s.t(key)}</SectionHeader>
            <ul className="record-list">
              {rows.map((r) => <ReasonRow key={r.feature} reason={r} good={key === "helped"} lang={s.lang} />)}
            </ul>
          </section>
        ))}
      </div>
      {tips.length > 0 && (
        <section className="source-panel">
          <SectionHeader>{s.t("tips")}</SectionHeader>
          <ul className="record-list">
            {tips.map((tip, i) => (
              <li className="tile" key={i}>
                <Icon name="lightbulb" color="var(--warn)" size={21} />
                <div className="tile-text">
                  <div className="tile-title">{tip.text}</div>
                  {tip.source != null && <div className="tile-subtitle">{`${s.t("source")}: ${tip.source.title}`}</div>}
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
      {dq != null && (
        <section className="source-panel" data-testid="data_quality_card">
          <SectionHeader>{s.t("data_quality_title")}</SectionHeader>
          <div className="verification-data">
            <div className="row">
              <Icon name="shield" color="var(--teal)" />
              <strong>{`${s.t("data_confidence")}: ${num2(Math.round((dq.confidence ?? 1.0) * 100), s.lang)}%`}</strong>
              <span className="spacer" />
              <span className="muted caption">{`${num2(dq.months_covered ?? 0, s.lang)} ${s.t("months")}`}</span>
            </div>
            {((dq.notes_bn ?? []) as unknown[]).map((note, i) => (
              <div className="note" key={i}>
                <span className="bullet">• </span>
                <span className="small">{String(note)}</span>
              </div>
            ))}
          </div>
        </section>
      )}
      {status === "needs_review" && <div className="notice notice-warn">{s.t(demo ? "review" : "review_pending")}</div>}
      {(status === "rejected" || status === "blocked") && <div className="notice notice-warn">{s.t(demo ? "rejected" : "assessment_ineligible")}</div>}
    </TLScaffold>
  );
}
