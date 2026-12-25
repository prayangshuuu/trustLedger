import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import type { Json } from "../lib/api";
import { Lang, bnText, num2, reasonText, sourceTitle, tipText } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, SectionHeader, TLScaffold, useShowError } from "../ui";

function ReasonRow({ reason, good, lang }: { reason: Json; good: boolean; lang: Lang }) {
  return (
    <li className="tile" data-testid={`reason_${reason.feature}`}>
      <Icon
        name={good ? "check_circle" : "warning"}
        size={21}
        color={good ? "var(--good)" : "var(--warn)"}
      />
      <div className="tile-text">
        <div className="tile-title semibold">{reasonText(reason as Parameters<typeof reasonText>[0], lang)}</div>
      </div>
    </li>
  );
}

export default function Reasons() {
  const s = useAppState();
  const navigate = useNavigate();
  const showError = useShowError(s);
  const [asking, setAsking] = useState(false);
  const [asked, setAsked] = useState(false);
  const result = s.result;
  const d = s.decision;
  if (result == null || d == null) return null;
  const reasons = (d.reasons ?? []) as Json[];
  const good = reasons.filter((r) => r.kind === "good");
  const bad = reasons.filter((r) => r.kind === "bad");
  const tips = (result.grounded_tips ?? []) as Json[];
  const status = result.status as string;
  const demo = s.isDemoBorrower;
  const dq = result.data_quality ?? d.data_quality ?? s.lastDataQuality;

  const askPerson = async () => {
    setAsking(true);
    try {
      await s.api.requestReview(s.applicationId!);
      setAsked(true);
    } catch (e) {
      showError(e, askPerson);
    } finally {
      setAsking(false);
    }
  };

  const names = (rows: Json[]) => rows.map((r) => reasonText(r as Parameters<typeof reasonText>[0], "en").toLowerCase()).join(", ");
  const summary = s.lang === "bn" ? bnText(result.summary_bn ?? "") : [
    `${s.t("summary_score")} ${d.score}.`,
    good.length > 0 && `${s.t("helped")}: ${names(good)}.`,
    bad.length > 0 && `${s.t("improve")}: ${names(bad)}.`,
  ].filter(Boolean).join(" ");
  const notes: string[] = s.lang === "en" && dq?.notes_en?.length ? dq.notes_en : (dq?.notes_bn ?? []).map(bnText);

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
      {summary && <p className="notice summary">{summary}</p>}
      {s.aiAvailable && <div className="wrap"><Link className="btn btn-outlined" data-testid="ask_ai" to="/assistant"><Icon name="sms" size={18} /> {s.t("assistant_ask_score")}</Link></div>}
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
                  <div className="tile-title">{tipText(tip as { feature: string; text: string }, s.lang)}</div>
                  {tip.source != null && <div className="tile-subtitle">{`${s.t("source")}: ${sourceTitle(tip.source.title, s.lang)}`}</div>}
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
            {[...new Set(notes)].map((note, i) => (
              <div className="note" key={i}>
                <span className="bullet">• </span>
                <span className="small">{note}</span>
              </div>
            ))}
          </div>
        </section>
      )}
      {status === "needs_review" && <div className="notice notice-warn">{s.t(demo ? "review" : "review_pending")}</div>}
      {(status === "rejected" || status === "blocked") && <div className="notice notice-warn">{s.t(demo ? "rejected" : "assessment_ineligible")}</div>}
      {(status === "rejected" || status === "blocked") && s.applicationId && (
        <section className="source-panel">
          <p role="status">{s.t(asked ? "asked_person" : "ask_person_note")}</p>
          {!asked && <button className="btn btn-outlined" data-testid="ask_person" disabled={asking} onClick={() => void askPerson()}>{s.t("ask_person")}</button>}
        </section>
      )}
    </TLScaffold>
  );
}
